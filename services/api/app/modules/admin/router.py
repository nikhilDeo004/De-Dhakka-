import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import require_roles
from app.core.database import get_db
from app.core.responses import ApiResponse
from app.models.admin_action import AdminAction
from app.models.garage import GarageProfile
from app.models.safety import SafetyIncident
from app.models.user import User
from app.modules.notifications.service import notify
from app.schemas.admin import IncidentReview, MemberModeration

router = APIRouter(prefix="/admin", tags=["admin operations"])


@router.get("/overview", response_model=ApiResponse[dict])
def overview(_: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    users = db.scalars(select(User)).all()
    garages = db.scalars(select(GarageProfile)).all()
    incidents = db.scalars(select(SafetyIncident)).all()
    return ApiResponse(message="Admin overview loaded", data={
        "members_total": len(users),
        "members_active": sum(1 for item in users if item.is_active),
        "garages_pending": sum(1 for item in garages if item.verification_status == "pending"),
        "garages_verified": sum(1 for item in garages if item.verification_status == "verified"),
        "incidents_open": sum(1 for item in incidents if item.status == "open"),
        "incidents_in_review": sum(1 for item in incidents if item.status == "in_review"),
        "incidents_resolved": sum(1 for item in incidents if item.status == "resolved"),
    })


@router.get("/actions", response_model=ApiResponse[list[dict]])
def list_admin_actions(_: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    items = db.scalars(select(AdminAction).order_by(AdminAction.created_at.desc()).limit(100)).all()
    return ApiResponse(message="Admin audit log loaded", data=[{
        "id": str(item.id), "action_type": item.action_type, "target_type": item.target_type,
        "target_id": item.target_id, "reason": item.reason, "details": item.details,
        "created_at": item.created_at,
    } for item in items])


@router.get("/members", response_model=ApiResponse[list[dict]])
def list_members(_: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    items = db.scalars(select(User).order_by(User.created_at.desc()).limit(200)).all()
    return ApiResponse(message="Member directory loaded", data=[{
        "id": str(item.id), "full_name": item.full_name, "phone": item.phone,
        "role": item.role, "is_active": item.is_active, "created_at": item.created_at,
    } for item in items])


@router.patch("/members/{member_id}/status", response_model=ApiResponse[dict])
def moderate_member(member_id: uuid.UUID, payload: MemberModeration, admin: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    member = db.get(User, member_id)
    if member is None:
        raise HTTPException(status_code=404, detail="Member not found")
    if member.role == "admin":
        raise HTTPException(status_code=403, detail="Admin accounts cannot be suspended through member moderation")
    if member.id == admin.id:
        raise HTTPException(status_code=403, detail="You cannot suspend your own account")
    if not payload.is_active and not member.is_active:
        return ApiResponse(message="Member is already suspended", data={"id": str(member.id), "is_active": False})
    member.is_active = payload.is_active
    db.add(AdminAction(admin_user_id=admin.id, action_type="member_status_changed", target_type="user", target_id=str(member.id), reason=payload.reason, details={"is_active": payload.is_active}))
    db.commit()
    return ApiResponse(message="Member status updated", data={
        "id": str(member.id), "full_name": member.full_name, "is_active": member.is_active,
        "reason": payload.reason,
    })


@router.patch("/incidents/{incident_id}", response_model=ApiResponse[dict])
def review_incident(incident_id: uuid.UUID, payload: IncidentReview, admin: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    if payload.status not in {"open", "in_review", "resolved", "dismissed"}:
        raise HTTPException(status_code=422, detail="Status must be open, in_review, resolved, or dismissed")
    incident = db.get(SafetyIncident, incident_id)
    if incident is None:
        raise HTTPException(status_code=404, detail="Safety incident not found")
    incident.status = payload.status
    incident.review_note = payload.review_note
    incident.reviewed_by = admin.id
    incident.reviewed_at = datetime.now(timezone.utc)
    db.add(AdminAction(admin_user_id=admin.id, action_type="safety_incident_reviewed", target_type="safety_incident", target_id=str(incident.id), reason=payload.review_note or "Incident status updated", details={"status": payload.status}))
    notify(db, incident.reporter_user_id, "safety_incident_update", "Safety report updated", f"Your safety incident is now marked {payload.status.replace(chr(95), chr(32))}.", {"incident_id": str(incident.id), "status": payload.status})
    db.commit()
    db.refresh(incident)
    return ApiResponse(message="Safety incident review updated", data={
        "id": str(incident.id), "incident_type": incident.incident_type, "status": incident.status,
        "review_note": incident.review_note, "reviewed_at": incident.reviewed_at,
    })
