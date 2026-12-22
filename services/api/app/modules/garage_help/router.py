import math
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import current_user, require_roles
from app.core.database import get_db
from app.core.responses import ApiResponse
from app.models.garage import GarageProfile
from app.models.garage_help import GarageHelpRequest
from app.models.user import User
from app.modules.notifications.service import notify
from app.schemas.garage_help import GarageCancel, GarageDecision, GarageHelpCreate, GarageJobStatus, GarageQuote

router = APIRouter(prefix="/garage-help", tags=["garage help"])


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6_371_000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dlat, dlon = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlon / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def request_data(job: GarageHelpRequest, garage: GarageProfile, include_location: bool = True) -> dict:
    data = {
        "id": str(job.id),
        "rider_id": str(job.rider_id),
        "garage_id": str(job.garage_id),
        "garage_name": garage.business_name,
        "issue_description": job.issue_description,
        "service_requested": job.service_requested,
        "vehicle_type": job.vehicle_type,
        "location_label": job.location_label,
        "status": job.status,
        "quote_amount_inr": job.quote_amount_inr,
        "quote_note": job.quote_note,
        "cancellation_reason": job.cancellation_reason,
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "quoted_at": job.quoted_at.isoformat() if job.quoted_at else None,
        "approved_at": job.approved_at.isoformat() if job.approved_at else None,
        "completed_at": job.completed_at.isoformat() if job.completed_at else None,
    }
    if include_location:
        data["latitude"] = job.latitude
        data["longitude"] = job.longitude
    return data


@router.get("/nearby", response_model=ApiResponse[list[dict]])
def nearby_garages(
    latitude: float = Query(ge=-90, le=90),
    longitude: float = Query(ge=-180, le=180),
    vehicle_type: str = Query(pattern="^(scooter|motorbike|moped)$"),
    service: str | None = Query(default=None, min_length=2, max_length=60),
    db: Session = Depends(get_db),
    _: User = Depends(current_user),
):
    garages = db.scalars(select(GarageProfile).where(
        GarageProfile.verification_status == "verified",
        GarageProfile.latitude.is_not(None),
        GarageProfile.longitude.is_not(None),
    )).all()
    matches = []
    for garage in garages:
        if vehicle_type not in garage.vehicle_types:
            continue
        if service and service.casefold() not in [item.casefold() for item in garage.services]:
            continue
        distance = distance_m(latitude, longitude, garage.latitude, garage.longitude)
        if distance <= garage.service_radius_m:
            matches.append({
                "id": str(garage.id),
                "business_name": garage.business_name,
                "address": garage.address,
                "pincode": garage.pincode,
                "services": garage.services,
                "vehicle_types": garage.vehicle_types,
                "distance_m": round(distance),
            })
    matches.sort(key=lambda item: item["distance_m"])
    return ApiResponse(message="Nearby verified garages loaded", data=matches[:50])


@router.post("/requests", response_model=ApiResponse[dict])
def create_garage_request(payload: GarageHelpCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    try:
        garage_id = uuid.UUID(payload.garage_id)
    except ValueError:
        raise HTTPException(status_code=422, detail="Invalid garage ID")
    garage = db.get(GarageProfile, garage_id)
    if garage is None or garage.verification_status != "verified" or garage.latitude is None or garage.longitude is None:
        raise HTTPException(status_code=404, detail="Verified garage with a service location not found")
    if payload.vehicle_type not in garage.vehicle_types or payload.service_requested.casefold() not in [item.casefold() for item in garage.services]:
        raise HTTPException(status_code=422, detail="This garage does not list the requested vehicle type and service")
    distance = distance_m(payload.latitude, payload.longitude, garage.latitude, garage.longitude)
    if distance > garage.service_radius_m:
        raise HTTPException(status_code=422, detail="Your location is outside this garage's service radius")
    active = db.scalar(select(GarageHelpRequest).where(
        GarageHelpRequest.rider_id == user.id,
        GarageHelpRequest.status.in_(["requested", "quoted", "approved", "in_progress"]),
    ))
    if active:
        raise HTTPException(status_code=409, detail="You already have an active Garage Help request")
    job = GarageHelpRequest(
        rider_id=user.id,
        garage_id=garage.id,
        issue_description=payload.issue_description.strip(),
        service_requested=payload.service_requested.strip(),
        vehicle_type=payload.vehicle_type,
        latitude=payload.latitude,
        longitude=payload.longitude,
        location_label=payload.location_label.strip(),
    )
    db.add(job)
    notify(db, garage.owner_user_id, "garage_request_received", "New Garage Help request", f"A rider requested {job.service_requested}. Review the request and send a quote.", {"request_id": str(job.id)})
    db.commit()
    db.refresh(job)
    return ApiResponse(message="Garage Help request sent. Wait for the garage's quote.", data=request_data(job, garage))


@router.get("/requests/incoming", response_model=ApiResponse[list[dict]])
def incoming_requests(user: User = Depends(require_roles("garage")), db: Session = Depends(get_db)):
    garage = db.scalar(select(GarageProfile).where(GarageProfile.owner_user_id == user.id, GarageProfile.verification_status == "verified"))
    if garage is None:
        raise HTTPException(status_code=403, detail="A verified garage profile is required")
    jobs = db.scalars(select(GarageHelpRequest).where(
        GarageHelpRequest.garage_id == garage.id,
        GarageHelpRequest.status == "requested",
    ).order_by(GarageHelpRequest.created_at)).all()
    return ApiResponse(message="Incoming garage requests loaded", data=[request_data(job, garage) for job in jobs])


@router.get("/requests/{request_id}", response_model=ApiResponse[dict])
def get_garage_request(request_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    job = db.get(GarageHelpRequest, request_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Garage Help request not found")
    garage = db.get(GarageProfile, job.garage_id)
    if user.id != job.rider_id and (garage is None or garage.owner_user_id != user.id):
        raise HTTPException(status_code=403, detail="This request does not belong to your account")
    return ApiResponse(message="Garage Help request loaded", data=request_data(job, garage))


@router.patch("/requests/{request_id}/quote", response_model=ApiResponse[dict])
def submit_quote(request_id: uuid.UUID, payload: GarageQuote, user: User = Depends(require_roles("garage")), db: Session = Depends(get_db)):
    job = db.get(GarageHelpRequest, request_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Garage Help request not found")
    garage = db.get(GarageProfile, job.garage_id)
    if garage is None or garage.owner_user_id != user.id:
        raise HTTPException(status_code=403, detail="Only the selected garage can quote this request")
    if garage.verification_status != "verified" or job.status != "requested":
        raise HTTPException(status_code=409, detail="This request is not available for a quote")
    job.quote_amount_inr = payload.amount_inr
    job.quote_note = payload.note.strip() if payload.note else None
    job.status = "quoted"
    job.quoted_at = datetime.now(timezone.utc)
    notify(db, job.rider_id, "garage_quote_received", "Your garage sent a quote", f"{garage.business_name} quoted ₹{job.quote_amount_inr}. Review it before approving.", {"request_id": str(job.id)})
    db.commit()
    db.refresh(job)
    return ApiResponse(message="Quote sent to rider for approval", data=request_data(job, garage))


@router.patch("/requests/{request_id}/decision", response_model=ApiResponse[dict])
def decide_quote(request_id: uuid.UUID, payload: GarageDecision, user: User = Depends(current_user), db: Session = Depends(get_db)):
    job = db.get(GarageHelpRequest, request_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Garage Help request not found")
    if job.rider_id != user.id:
        raise HTTPException(status_code=403, detail="Only the requesting rider can decide on this quote")
    if job.status != "quoted":
        raise HTTPException(status_code=409, detail="There is no pending quote to decide")
    if payload.decision == "approve":
        job.status = "approved"
        job.approved_at = datetime.now(timezone.utc)
    else:
        job.status = "cancelled"
        job.cancellation_reason = payload.reason or "Rider declined the quote"
    garage = db.get(GarageProfile, job.garage_id)
    notify(db, garage.owner_user_id if garage else None, f"garage_quote_{payload.decision}", f"Rider {payload.decision}d your quote", f"The rider {payload.decision}d the quote for {job.service_requested}.", {"request_id": str(job.id)})
    db.commit()
    db.refresh(job)
    return ApiResponse(message="Garage quote decision saved", data=request_data(job, garage))


@router.patch("/requests/{request_id}/status", response_model=ApiResponse[dict])
def update_job_status(request_id: uuid.UUID, payload: GarageJobStatus, user: User = Depends(require_roles("garage")), db: Session = Depends(get_db)):
    job = db.get(GarageHelpRequest, request_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Garage Help request not found")
    garage = db.get(GarageProfile, job.garage_id)
    if garage is None or garage.owner_user_id != user.id:
        raise HTTPException(status_code=403, detail="Only the selected garage can update this job")
    expected = {"in_progress": "approved", "completed": "in_progress"}
    if job.status != expected[payload.status]:
        raise HTTPException(status_code=409, detail=f"Cannot move request from {job.status} to {payload.status}")
    job.status = payload.status
    if payload.status == "completed":
        job.completed_at = datetime.now(timezone.utc)
    notify(db, job.rider_id, f"garage_{payload.status}", f"Garage job {payload.status.replace('_', ' ')}", f"{garage.business_name} marked your job {payload.status.replace('_', ' ')}.", {"request_id": str(job.id)})
    db.commit()
    db.refresh(job)
    return ApiResponse(message=f"Garage job marked {payload.status}", data=request_data(job, garage))


@router.post("/requests/{request_id}/cancel", response_model=ApiResponse[dict])
def cancel_garage_request(request_id: uuid.UUID, payload: GarageCancel, user: User = Depends(current_user), db: Session = Depends(get_db)):
    job = db.get(GarageHelpRequest, request_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Garage Help request not found")
    if job.rider_id != user.id:
        raise HTTPException(status_code=403, detail="Only the requesting rider can cancel this request")
    if job.status not in ("requested", "quoted", "approved"):
        raise HTTPException(status_code=409, detail="A Garage Help request cannot be cancelled after work has started or finished")
    job.status = "cancelled"
    job.cancellation_reason = payload.reason.strip() if payload.reason else "Cancelled by rider"
    garage = db.get(GarageProfile, job.garage_id)
    notify(db, garage.owner_user_id if garage else None, "garage_request_cancelled", "Garage Help request cancelled", "The rider cancelled this request.", {"request_id": str(job.id)})
    db.commit()
    db.refresh(job)
    return ApiResponse(message="Garage Help request cancelled", data=request_data(job, garage))


@router.get("/jobs/mine", response_model=ApiResponse[list[dict]])
def my_garage_jobs(user: User = Depends(require_roles("garage")), db: Session = Depends(get_db)):
    garage = db.scalar(select(GarageProfile).where(
        GarageProfile.owner_user_id == user.id,
        GarageProfile.verification_status == "verified",
    ))
    if garage is None:
        raise HTTPException(status_code=403, detail="A verified garage profile is required")
    jobs = db.scalars(select(GarageHelpRequest).where(
        GarageHelpRequest.garage_id == garage.id,
        GarageHelpRequest.status.in_(["approved", "in_progress", "completed"]),
    ).order_by(GarageHelpRequest.updated_at.desc()).limit(50)).all()
    return ApiResponse(message="Garage jobs loaded", data=[request_data(job, garage) for job in jobs])
