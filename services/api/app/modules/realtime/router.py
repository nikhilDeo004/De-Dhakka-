import asyncio
import json
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, WebSocket, WebSocketDisconnect
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import SessionLocal
from app.core.security import decode_token
from app.models.garage import GarageProfile
from app.models.garage_help import GarageHelpRequest
from app.models.push_help import PushHelpRequest
from app.models.user import User

router = APIRouter(tags=["realtime"])


async def authenticated_user(websocket: WebSocket, db: Session) -> tuple[User, int] | None:
    try:
        raw = await asyncio.wait_for(websocket.receive_text(), timeout=8)
        token = json.loads(raw).get("access_token")
        if not isinstance(token, str) or not token:
            return None
        claims = decode_token(token)
        if claims.get("type") != "access":
            return None
        user = db.get(User, uuid.UUID(claims["sub"]))
        expiry = int(claims["exp"])
        return (user, expiry) if user and user.is_active else None
    except (asyncio.TimeoutError, ValueError, KeyError, TypeError, AttributeError, json.JSONDecodeError):
        return None


async def accept_authenticated(websocket: WebSocket, db: Session) -> tuple[User, int] | None:
    origin = websocket.headers.get("origin")
    if origin and origin not in settings.allowed_origins:
        await websocket.close(code=4403, reason="Origin not allowed")
        return None
    await websocket.accept()
    identity = await authenticated_user(websocket, db)
    if identity is None:
        await websocket.close(code=4401, reason="Authentication failed")
    return identity


async def session_is_active(websocket: WebSocket, db: Session, user_id: uuid.UUID, token_expiry: int) -> bool:
    if datetime.now(timezone.utc).timestamp() >= token_expiry:
        await websocket.close(code=4401, reason="Access token expired")
        return False
    db.expire_all()
    user = db.get(User, user_id)
    if user is None or not user.is_active:
        await websocket.close(code=4401, reason="Account is inactive")
        return False
    return True


@router.websocket("/ws/push-help/requests/{request_id}")
async def watch_push_request(websocket: WebSocket, request_id: uuid.UUID):
    db = SessionLocal()
    try:
        identity = await accept_authenticated(websocket, db)
        if identity is None:
            return
        user, token_expiry = identity
        previous = None
        last_heartbeat = asyncio.get_running_loop().time()
        while True:
            if not await session_is_active(websocket, db, user.id, token_expiry):
                return
            job = db.get(PushHelpRequest, request_id)
            if job is None:
                await websocket.close(code=4404, reason="Request not found")
                return
            if user.id not in (job.rider_id, job.helper_id):
                await websocket.close(code=4403, reason="Not a request participant")
                return
            state = {
                "id": str(job.id), "rider_id": str(job.rider_id),
                "helper_id": str(job.helper_id) if job.helper_id else None,
                "issue_description": job.issue_description, "location_label": job.location_label,
                "destination_label": job.destination_label, "offered_fare_inr": job.offered_fare_inr,
                "status": job.status, "latitude": job.latitude, "longitude": job.longitude,
                "expires_at": job.expires_at.isoformat(),
                "helper_location": ({
                    "latitude": db.get(User, job.helper_id).current_latitude,
                    "longitude": db.get(User, job.helper_id).current_longitude,
                    "updated_at": db.get(User, job.helper_id).location_updated_at.isoformat(),
                } if job.helper_id and db.get(User, job.helper_id) and db.get(User, job.helper_id).current_latitude is not None and db.get(User, job.helper_id).location_updated_at and (datetime.now(timezone.utc) - db.get(User, job.helper_id).location_updated_at).total_seconds() <= 120 else None),
            }
            signature = json.dumps(state, sort_keys=True)
            if signature != previous:
                await websocket.send_json({"type": "request.updated", "data": state})
                previous = signature
            now = asyncio.get_running_loop().time()
            if now - last_heartbeat >= 20:
                await websocket.send_json({"type": "heartbeat"})
                last_heartbeat = now
            if job.status in {"completed", "cancelled"}:
                await websocket.close(code=1000, reason="Request finished")
                return
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        return
    finally:
        db.close()


@router.websocket("/ws/garage-help/requests/{request_id}")
async def watch_garage_request(websocket: WebSocket, request_id: uuid.UUID):
    db = SessionLocal()
    try:
        identity = await accept_authenticated(websocket, db)
        if identity is None:
            return
        user, token_expiry = identity
        previous = None
        last_heartbeat = asyncio.get_running_loop().time()
        while True:
            if not await session_is_active(websocket, db, user.id, token_expiry):
                return
            job = db.get(GarageHelpRequest, request_id)
            if job is None:
                await websocket.close(code=4404, reason="Request not found")
                return
            garage = db.get(GarageProfile, job.garage_id)
            if user.id != job.rider_id and (garage is None or garage.owner_user_id != user.id):
                await websocket.close(code=4403, reason="Not a request participant")
                return
            state = {
                "id": str(job.id), "rider_id": str(job.rider_id),
                "garage_id": str(job.garage_id), "garage_name": garage.business_name if garage else "Garage",
                "issue_description": job.issue_description, "service_requested": job.service_requested,
                "vehicle_type": job.vehicle_type, "location_label": job.location_label,
                "status": job.status, "quote_amount_inr": job.quote_amount_inr,
                "quote_note": job.quote_note, "cancellation_reason": job.cancellation_reason,
                "latitude": job.latitude, "longitude": job.longitude,
                "created_at": job.created_at.isoformat() if job.created_at else None,
            }
            signature = json.dumps(state, sort_keys=True)
            if signature != previous:
                await websocket.send_json({"type": "request.updated", "data": state})
                previous = signature
            now = asyncio.get_running_loop().time()
            if now - last_heartbeat >= 20:
                await websocket.send_json({"type": "heartbeat"})
                last_heartbeat = now
            if job.status in {"completed", "cancelled"}:
                await websocket.close(code=1000, reason="Request finished")
                return
            await asyncio.sleep(2)
    except WebSocketDisconnect:
        return
    finally:
        db.close()
