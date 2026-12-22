import math
import uuid
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import and_, or_, select, update
from sqlalchemy.orm import Session

from app.api.deps import current_user
from app.core.database import get_db
from app.core.responses import ApiResponse
from app.models.push_help import PushHelpRequest
from app.models.user import User
from app.modules.push_help.matching import current_matching_radius, effective_request_status
from app.modules.notifications.service import notify
from app.schemas.push_help import CancelRequest, LocationUpdate, PushHelpCreate, StatusUpdate

router = APIRouter(prefix="/push-help", tags=["push help"])
REQUEST_TTL_MINUTES = 15
INITIAL_MATCH_RADIUS_M = 1000


def distance_m(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    radius = 6_371_000
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dlat, dlon = math.radians(lat2 - lat1), math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dlon / 2) ** 2
    return 2 * radius * math.asin(math.sqrt(a))


def request_data(job: PushHelpRequest, include_location: bool = True) -> dict:
    now = datetime.now(timezone.utc)
    status = effective_request_status(job.status, job.expires_at, now)
    data = {
        "id": str(job.id),
        "rider_id": str(job.rider_id),
        "helper_id": str(job.helper_id) if job.helper_id else None,
        "issue_description": job.issue_description,
        "location_label": job.location_label,
        "destination_label": job.destination_label,
        "offered_fare_inr": job.offered_fare_inr,
        "matching_radius_m": current_matching_radius(job.created_at, now) if status == "open" else job.matching_radius_m,
        "status": status,
        "created_at": job.created_at.isoformat() if job.created_at else None,
        "expires_at": job.expires_at.isoformat(),
    }
    if include_location:
        data["latitude"] = job.latitude
        data["longitude"] = job.longitude
    return data


@router.put("/location", response_model=ApiResponse[dict])
def update_helper_location(payload: LocationUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not user.helper_enabled:
        raise HTTPException(status_code=403, detail="Enable helper mode before sharing helper location")
    user.current_latitude = payload.latitude
    user.current_longitude = payload.longitude
    user.location_updated_at = datetime.now(timezone.utc)
    db.commit()
    return ApiResponse(message="Helper location updated", data={"updated": True})


@router.post("/requests", response_model=ApiResponse[dict])
def create_request(payload: PushHelpCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    active = db.scalar(select(PushHelpRequest).where(
        PushHelpRequest.rider_id == user.id,
        or_(
            PushHelpRequest.status.in_(["accepted", "arrived", "in_progress"]),
            and_(PushHelpRequest.status == "open", PushHelpRequest.expires_at > now),
        ),
    ))
    if active:
        raise HTTPException(status_code=409, detail="You already have an active Push Help request")
    job = PushHelpRequest(
        rider_id=user.id,
        issue_description=payload.issue_description.strip(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        location_label=payload.location_label.strip(),
        destination_label=payload.destination_label.strip() if payload.destination_label else None,
        offered_fare_inr=payload.offered_fare_inr,
        matching_radius_m=INITIAL_MATCH_RADIUS_M,
        expires_at=now + timedelta(minutes=REQUEST_TTL_MINUTES),
    )
    db.add(job)
    db.commit()
    db.refresh(job)
    return ApiResponse(message="Push Help request created. Nearby helpers can now respond.", data=request_data(job))


@router.get("/nearby", response_model=ApiResponse[list[dict]])
def nearby_requests(user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not user.helper_enabled:
        raise HTTPException(status_code=403, detail="Enable helper mode to view nearby requests")
    now = datetime.now(timezone.utc)
    if user.current_latitude is None or user.current_longitude is None or user.location_updated_at is None or now - user.location_updated_at > timedelta(minutes=15):
        raise HTTPException(status_code=422, detail="Share a fresh location to find nearby requests")
    jobs = db.scalars(select(PushHelpRequest).where(
        PushHelpRequest.status == "open",
        PushHelpRequest.expires_at > now,
        PushHelpRequest.rider_id != user.id,
    ).order_by(PushHelpRequest.created_at.desc()).limit(100)).all()
    matches = []
    for job in jobs:
        distance = distance_m(user.current_latitude, user.current_longitude, job.latitude, job.longitude)
        effective_radius = min(user.helper_radius_m, current_matching_radius(job.created_at, now))
        if distance <= effective_radius:
            item = request_data(job, include_location=False)
            item["distance_m"] = round(distance)
            item["effective_matching_radius_m"] = effective_radius
            matches.append(item)
    return ApiResponse(message="Nearby requests loaded", data=matches)


@router.put("/requests/{request_id}/location", response_model=ApiResponse[dict])
def update_assigned_helper_location(
    request_id: uuid.UUID,
    payload: LocationUpdate,
    user: User = Depends(current_user),
    db: Session = Depends(get_db),
):
    job = db.get(PushHelpRequest, request_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Request not found")
    if job.helper_id != user.id:
        raise HTTPException(status_code=403, detail="Only the assigned helper can share location for this request")
    if job.status not in ("accepted", "arrived"):
        raise HTTPException(status_code=409, detail="Location sharing is available only while travelling to the rider")
    user.current_latitude = payload.latitude
    user.current_longitude = payload.longitude
    user.location_updated_at = datetime.now(timezone.utc)
    db.commit()
    return ApiResponse(message="Helper location shared", data={"updated": True})


@router.get("/requests/{request_id}", response_model=ApiResponse[dict])
def get_request(request_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    job = db.get(PushHelpRequest, request_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Request not found")
    if user.id not in (job.rider_id, job.helper_id):
        raise HTTPException(status_code=403, detail="This request is not assigned to your account")
    return ApiResponse(message="Push Help request loaded", data=request_data(job))


@router.post("/requests/{request_id}/accept", response_model=ApiResponse[dict])
def accept_request(request_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    now = datetime.now(timezone.utc)
    if not user.helper_enabled or user.current_latitude is None or user.current_longitude is None or user.location_updated_at is None or now - user.location_updated_at > timedelta(minutes=15):
        raise HTTPException(status_code=403, detail="Enable helper mode and share a fresh location first")
    job = db.get(PushHelpRequest, request_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Request not found")
    distance = distance_m(user.current_latitude, user.current_longitude, job.latitude, job.longitude)
    if user.id == job.rider_id or distance > min(user.helper_radius_m, current_matching_radius(job.created_at, now)):
        raise HTTPException(status_code=403, detail="Request is outside your eligible service radius")
    result = db.execute(update(PushHelpRequest).where(
        PushHelpRequest.id == request_id,
        PushHelpRequest.status == "open",
        PushHelpRequest.expires_at > now,
    ).values(helper_id=user.id, status="accepted", accepted_at=now))
    if result.rowcount != 1:
        db.rollback()
        raise HTTPException(status_code=409, detail="This request has already been accepted, cancelled or expired")
    notify(db, job.rider_id, "push_helper_accepted", "A helper accepted your request", "Your Push Help request has a helper. Coordinate safely.", {"request_id": str(job.id)})
    db.commit()
    db.refresh(job)
    return ApiResponse(message="Request accepted. Contact and meet safely.", data=request_data(job))


@router.patch("/requests/{request_id}/status", response_model=ApiResponse[dict])
def update_status(request_id: uuid.UUID, payload: StatusUpdate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    job = db.get(PushHelpRequest, request_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Request not found")
    if job.helper_id != user.id:
        raise HTTPException(status_code=403, detail="Only the assigned helper can update this request")
    transitions = {"arrived": "accepted", "in_progress": "arrived", "completed": "in_progress"}
    expected = transitions[payload.status]
    if job.status != expected:
        raise HTTPException(status_code=409, detail=f"Cannot move request from {job.status} to {payload.status}")
    now = datetime.now(timezone.utc)
    job.status = payload.status
    if payload.status == "arrived":
        job.arrived_at = now
    elif payload.status == "in_progress":
        job.started_at = now
    elif payload.status == "completed":
        job.completed_at = now
    notify(db, job.rider_id, f"push_{payload.status}", f"Push Help: {payload.status.replace('_', ' ')}", f"Your helper marked the request {payload.status.replace('_', ' ')}.", {"request_id": str(job.id)})
    db.commit()
    db.refresh(job)
    return ApiResponse(message=f"Request marked {payload.status}", data=request_data(job))


@router.post("/requests/{request_id}/cancel", response_model=ApiResponse[dict])
def cancel_request(request_id: uuid.UUID, payload: CancelRequest, user: User = Depends(current_user), db: Session = Depends(get_db)):
    job = db.get(PushHelpRequest, request_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Request not found")
    if job.rider_id != user.id:
        raise HTTPException(status_code=403, detail="Only the rider who created this request can cancel it")
    if job.status == "open" and job.expires_at <= datetime.now(timezone.utc):
        raise HTTPException(status_code=409, detail="This request has expired")
    if job.status not in ("open", "accepted", "arrived"):
        raise HTTPException(status_code=409, detail="A request cannot be cancelled after help has started or finished")
    job.status = "cancelled"
    job.cancellation_reason = payload.reason
    if job.helper_id:
        notify(db, job.helper_id, "push_cancelled", "Push Help request cancelled", "The rider cancelled the request.", {"request_id": str(job.id)})
    db.commit()
    return ApiResponse(message="Push Help request cancelled", data=request_data(job))
