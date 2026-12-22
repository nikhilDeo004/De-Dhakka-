import uuid

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import current_user, require_roles
from app.core.database import get_db
from app.core.responses import ApiResponse
from app.models.safety import EmergencyContact, SafetyIncident
from app.models.user import User
from app.modules.notifications.service import notify
from app.schemas.safety import EmergencyContactCreate, SafetyReportCreate, SafetySOSCreate

router = APIRouter(prefix="/safety", tags=["safety"])


def contact_data(item: EmergencyContact) -> dict:
    return {"id": str(item.id), "name": item.name, "phone": item.phone, "relationship": item.relationship}


def incident_data(item: SafetyIncident) -> dict:
    return {
        "id": str(item.id), "incident_type": item.incident_type, "description": item.description,
        "latitude": item.latitude, "longitude": item.longitude, "location_label": item.location_label,
        "status": item.status, "created_at": item.created_at,
    }


@router.get("/emergency-contacts", response_model=ApiResponse[list[dict]])
def list_contacts(user: User = Depends(current_user), db: Session = Depends(get_db)):
    items = db.scalars(select(EmergencyContact).where(EmergencyContact.user_id == user.id).order_by(EmergencyContact.created_at)).all()
    return ApiResponse(message="Emergency contacts loaded", data=[contact_data(item) for item in items])


@router.post("/emergency-contacts", response_model=ApiResponse[dict], status_code=201)
def add_contact(payload: EmergencyContactCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    count = db.scalar(select(func.count()).select_from(EmergencyContact).where(EmergencyContact.user_id == user.id)) or 0
    if count >= 5:
        raise HTTPException(status_code=409, detail="You can save up to 5 emergency contacts")
    existing = db.scalar(select(EmergencyContact).where(EmergencyContact.user_id == user.id, EmergencyContact.phone == payload.phone))
    if existing:
        raise HTTPException(status_code=409, detail="This phone number is already saved")
    item = EmergencyContact(user_id=user.id, name=payload.name, phone=payload.phone, relationship=payload.relationship)
    db.add(item)
    db.commit()
    db.refresh(item)
    return ApiResponse(message="Emergency contact saved", data=contact_data(item))


@router.delete("/emergency-contacts/{contact_id}", response_model=ApiResponse[dict])
def delete_contact(contact_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = db.scalar(select(EmergencyContact).where(EmergencyContact.id == contact_id, EmergencyContact.user_id == user.id))
    if item is None:
        raise HTTPException(status_code=404, detail="Emergency contact not found")
    db.delete(item)
    db.commit()
    return ApiResponse(message="Emergency contact removed", data={"deleted": True})


@router.post("/sos", response_model=ApiResponse[dict], status_code=201)
def trigger_sos(payload: SafetySOSCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    contacts = db.scalars(select(EmergencyContact).where(EmergencyContact.user_id == user.id)).all()
    snapshot = [contact_data(item) for item in contacts]
    incident = SafetyIncident(
        reporter_user_id=user.id, incident_type="sos", description=payload.description,
        latitude=payload.latitude, longitude=payload.longitude, location_label=payload.location_label,
        contact_snapshot=snapshot,
    )
    db.add(incident)
    admins = db.scalars(select(User).where(User.role == "admin", User.is_active.is_(True))).all()
    for admin in admins:
        notify(db, admin.id, "safety_sos", "SOS alert created", f"{user.full_name} triggered an SOS. Contact them and follow the safety escalation process.", {"incident_id": str(incident.id)})
    registered_contacts = db.scalars(select(User).where(User.phone.in_([item.phone for item in contacts]), User.is_active.is_(True))).all() if contacts else []
    for contact_user in registered_contacts:
        if contact_user.id != user.id:
            notify(db, contact_user.id, "emergency_contact_sos", "Emergency contact SOS", f"{user.full_name} listed you as an emergency contact and triggered an SOS.", {"incident_id": str(incident.id)})
    db.commit()
    db.refresh(incident)
    return ApiResponse(message="SOS recorded. Call 112 now if anyone is in immediate danger. SMS/calls to contacts are not yet enabled.", data={
        **incident_data(incident),
        "saved_contacts": len(snapshot),
        "in_app_alerts_sent": len(admins) + len([item for item in registered_contacts if item.id != user.id]),
        "sms_or_phone_calls_sent": 0,
    })


@router.post("/reports", response_model=ApiResponse[dict], status_code=201)
def report_safety_incident(payload: SafetyReportCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    reported_id = None
    if payload.reported_user_id:
        try:
            reported_id = uuid.UUID(payload.reported_user_id)
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="Invalid reported user ID") from exc
        if reported_id == user.id or db.get(User, reported_id) is None:
            raise HTTPException(status_code=422, detail="Reported user is invalid")
    incident = SafetyIncident(
        reporter_user_id=user.id, reported_user_id=reported_id, incident_type="report",
        description=payload.description, latitude=payload.latitude, longitude=payload.longitude,
        location_label=payload.location_label,
    )
    db.add(incident)
    admins = db.scalars(select(User).where(User.role == "admin", User.is_active.is_(True))).all()
    for admin in admins:
        notify(db, admin.id, "safety_report", "Safety report submitted", "A member submitted a safety report requiring review.", {"incident_id": str(incident.id)})
    db.commit()
    db.refresh(incident)
    return ApiResponse(message="Safety report submitted for admin review", data=incident_data(incident))


@router.get("/incidents/mine", response_model=ApiResponse[list[dict]])
def my_incidents(user: User = Depends(current_user), db: Session = Depends(get_db)):
    items = db.scalars(select(SafetyIncident).where(SafetyIncident.reporter_user_id == user.id).order_by(SafetyIncident.created_at.desc()).limit(50)).all()
    return ApiResponse(message="Your safety incidents loaded", data=[incident_data(item) for item in items])


@router.get("/admin/incidents", response_model=ApiResponse[list[dict]])
def admin_incidents(_: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    items = db.scalars(select(SafetyIncident).order_by(SafetyIncident.created_at.desc()).limit(100)).all()
    return ApiResponse(message="Safety review queue loaded", data=[incident_data(item) for item in items])
