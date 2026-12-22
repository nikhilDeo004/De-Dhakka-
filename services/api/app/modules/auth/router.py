import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from google.auth.transport import requests as google_requests
from google.oauth2 import id_token
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core.config import settings
from app.core.database import get_db
from app.core.responses import ApiResponse
from app.core.security import create_access_token, create_refresh_token, hash_secret, verify_secret
from app.models.auth import OTPChallenge, RefreshSession
from app.models.user import User
from app.schemas.auth import GoogleLogin, OTPRequest, OTPVerify, ProfileUpdate, RefreshRequest, TokenPair, UserPublic
from app.services.otp import OTPDelivery, generate_otp, otp_expiry

router = APIRouter(prefix="/auth", tags=["authentication"])


def token_pair(db: Session, user: User) -> TokenPair:
    access = create_access_token(str(user.id), user.role)
    raw, digest, expiry = create_refresh_token(str(user.id))
    db.add(RefreshSession(user_id=user.id, token_hash=digest, expires_at=expiry))
    db.commit()
    return TokenPair(access_token=access, refresh_token=raw, expires_in=settings.access_token_minutes * 60)


def public_user(user: User) -> UserPublic:
    return UserPublic(id=str(user.id), phone=user.phone, email=user.email, full_name=user.full_name, upi_id=user.upi_id, role=user.role, language=user.language, phone_verified=user.phone_verified)


@router.post("/otp/request", response_model=ApiResponse[dict[str, str]])
def request_otp(payload: OTPRequest, db: Session = Depends(get_db)):
    phone = payload.phone.strip()
    code = generate_otp()
    challenge = OTPChallenge(phone=phone, code_hash=hash_secret(code), expires_at=otp_expiry())
    db.add(challenge)
    db.commit()
    try:
        OTPDelivery().send(phone, code)
    except RuntimeError as exc:
        db.delete(challenge)
        db.commit()
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    result = {"phone": phone, "message": "OTP sent"}
    if settings.app_env != "production":
        result["development_code"] = code
    return ApiResponse(message="OTP sent", data=result)


@router.post("/otp/verify", response_model=ApiResponse[dict])
def verify_otp(payload: OTPVerify, db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    challenge = db.scalar(select(OTPChallenge).where(OTPChallenge.phone == payload.phone.strip(), OTPChallenge.consumed_at.is_(None)).order_by(OTPChallenge.created_at.desc()))
    if challenge is None or challenge.expires_at < now or challenge.attempts >= settings.otp_max_attempts or not verify_secret(payload.code, challenge.code_hash):
        if challenge is not None:
            challenge.attempts += 1
            db.commit()
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")
    challenge.consumed_at = now
    user = db.scalar(select(User).where(User.phone == payload.phone.strip()))
    if user is None:
        user = User(id=uuid.uuid4(), phone=payload.phone.strip(), full_name=payload.full_name.strip(), upi_id=payload.upi_id, language=payload.language, role="member", phone_verified=True)
        db.add(user)
    else:
        user.phone_verified = True
        user.full_name = payload.full_name.strip()
        user.upi_id = payload.upi_id
        user.language = payload.language
    db.commit()
    pair = token_pair(db, user)
    return ApiResponse(message="Welcome to De Dhakka!", data={"tokens": pair.model_dump(), "user": public_user(user).model_dump()})


@router.post("/google", response_model=ApiResponse[dict])
def google_login(payload: GoogleLogin, db: Session = Depends(get_db)):
    if not settings.google_client_id:
        raise HTTPException(status_code=503, detail="Google sign-in is not configured")
    try:
        info = id_token.verify_oauth2_token(payload.credential, google_requests.Request(), settings.google_client_id)
    except ValueError as exc:
        raise HTTPException(status_code=401, detail="Invalid Google credential") from exc
    email = info.get("email")
    subject = info.get("sub")
    if not email or not subject or not info.get("email_verified"):
        raise HTTPException(status_code=401, detail="Verified Google email required")
    user = db.scalar(select(User).where(User.google_sub == subject)) or db.scalar(select(User).where(User.email == email))
    if user is None:
        user = User(email=email, google_sub=subject, full_name=info.get("name", "De Dhakka member"), role="member")
        db.add(user)
    else:
        user.google_sub = subject
    db.commit()
    pair = token_pair(db, user)
    return ApiResponse(message="Google sign-in successful", data={"tokens": pair.model_dump(), "user": public_user(user).model_dump()})


@router.post("/refresh", response_model=ApiResponse[dict])
def refresh(payload: RefreshRequest, db: Session = Depends(get_db)):
    digest = hash_secret(payload.refresh_token)
    session = db.scalar(select(RefreshSession).where(RefreshSession.token_hash == digest, RefreshSession.revoked_at.is_(None)))
    now = datetime.now(timezone.utc)
    if session is None or session.expires_at < now:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    user = db.get(User, session.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="Account unavailable")
    session.revoked_at = now
    db.commit()
    return ApiResponse(message="Session refreshed", data={"tokens": token_pair(db, user).model_dump()})


@router.post("/logout", response_model=ApiResponse[dict[str, bool]])
def logout(payload: RefreshRequest, db: Session = Depends(get_db)):
    session = db.scalar(select(RefreshSession).where(RefreshSession.token_hash == hash_secret(payload.refresh_token), RefreshSession.revoked_at.is_(None)))
    if session:
        session.revoked_at = datetime.now(timezone.utc)
        db.commit()
    return ApiResponse(message="Logged out", data={"logged_out": True})


@router.get("/me", response_model=ApiResponse[UserPublic])
def me(user: User = Depends(current_user)):
    return ApiResponse(message="Profile loaded", data=public_user(user))


@router.patch("/me", response_model=ApiResponse[UserPublic])
def update_me(payload: ProfileUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    for key, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, key, value)
    db.commit()
    db.refresh(user)
    return ApiResponse(message="Profile updated", data=public_user(user))
