from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import current_user, require_roles
from app.core.database import get_db
from app.core.responses import ApiResponse
from app.models.admin_action import AdminAction
from app.models.garage import GarageProfile
from app.models.user import User
from app.schemas.members import GarageRegistration, GarageReview, HelperSettingsUpdate

router = APIRouter(prefix="/members", tags=["member profiles"])


def garage_data(garage: GarageProfile) -> dict:
    return {
        "id": str(garage.id),
        "business_name": garage.business_name,
        "contact_phone": garage.contact_phone,
        "address": garage.address,
        "pincode": garage.pincode,
        "latitude": garage.latitude,
        "longitude": garage.longitude,
        "service_radius_m": garage.service_radius_m,
        "services": garage.services,
        "vehicle_types": garage.vehicle_types,
        "verification_status": garage.verification_status,
        "admin_note": garage.admin_note,
    }


@router.get("/me", response_model=ApiResponse[dict])
def member_profile(user: User = Depends(current_user), db: Session = Depends(get_db)):
    garage = db.scalar(select(GarageProfile).where(GarageProfile.owner_user_id == user.id))
    return ApiResponse(message="Member profile loaded", data={
        "id": str(user.id),
        "full_name": user.full_name,
        "role": user.role,
        "helper": {
            "enabled": user.helper_enabled,
            "licence_number": user.licence_number,
            "vehicle_type": user.vehicle_type,
            "vehicle_number": user.vehicle_number,
            "radius_m": user.helper_radius_m,
            "method": user.helper_method,
        },
        "garage": garage_data(garage) if garage else None,
    })


@router.put("/helper-settings", response_model=ApiResponse[dict])
def update_helper_settings(payload: HelperSettingsUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if payload.enabled and not all([payload.licence_number, payload.vehicle_type, payload.vehicle_number, payload.upi_id or user.upi_id]):
        raise HTTPException(status_code=422, detail="A valid licence, vehicle details and UPI ID are required to become a helper")
    user.helper_enabled = payload.enabled
    user.licence_number = payload.licence_number
    user.vehicle_type = payload.vehicle_type
    user.vehicle_number = payload.vehicle_number
    user.helper_radius_m = payload.radius_m
    user.helper_method = payload.method
    if payload.upi_id:
        user.upi_id = payload.upi_id
    db.commit()
    return ApiResponse(message="Helper settings updated", data={
        "enabled": user.helper_enabled,
        "radius_m": user.helper_radius_m,
        "method": user.helper_method,
    })


@router.post("/garage-registration", response_model=ApiResponse[dict])
def register_garage(payload: GarageRegistration, user: User = Depends(current_user), db: Session = Depends(get_db)):
    existing = db.scalar(select(GarageProfile).where(GarageProfile.owner_user_id == user.id))
    if existing:
        raise HTTPException(status_code=409, detail="A garage registration already exists for this account")
    garage = GarageProfile(
        owner_user_id=user.id,
        business_name=payload.business_name.strip(),
        contact_phone=payload.contact_phone.strip(),
        address=payload.address.strip(),
        pincode=payload.pincode.strip(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        service_radius_m=payload.service_radius_m,
        services=payload.services,
        vehicle_types=payload.vehicle_types,
        verification_status="pending",
    )
    db.add(garage)
    db.commit()
    db.refresh(garage)
    return ApiResponse(message="Garage application submitted for admin review", data=garage_data(garage))


@router.get("/garage-registration", response_model=ApiResponse[dict | None])
def get_garage_registration(user: User = Depends(current_user), db: Session = Depends(get_db)):
    garage = db.scalar(select(GarageProfile).where(GarageProfile.owner_user_id == user.id))
    return ApiResponse(message="Garage application loaded", data=garage_data(garage) if garage else None)


@router.get("/admin/garages", response_model=ApiResponse[list[dict]])
def pending_garages(_: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    garages = db.scalars(select(GarageProfile).where(GarageProfile.verification_status == "pending").order_by(GarageProfile.created_at)).all()
    return ApiResponse(message="Garage review queue loaded", data=[garage_data(garage) for garage in garages])


@router.patch("/admin/garages/{garage_id}", response_model=ApiResponse[dict])
def review_garage(garage_id: str, payload: GarageReview, admin: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    garage = db.scalar(select(GarageProfile).where(GarageProfile.id == garage_id))
    if garage is None:
        raise HTTPException(status_code=404, detail="Garage application not found")
    garage.verification_status = payload.decision
    garage.admin_note = payload.note
    owner = db.get(User, garage.owner_user_id)
    if payload.decision == "verified":
        owner.role = "garage"
    elif owner.role == "garage":
        owner.role = "rider"
    db.add(AdminAction(admin_user_id=admin.id, action_type="garage_application_reviewed", target_type="garage", target_id=str(garage.id), reason=payload.note or f"Garage {payload.decision}", details={"decision": payload.decision, "owner_user_id": str(owner.id)}))
    db.commit()
    db.refresh(garage)
    return ApiResponse(message="Garage application reviewed", data=garage_data(garage))
