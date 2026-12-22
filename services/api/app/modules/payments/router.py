import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import current_user, require_roles
from app.core.database import get_db
from app.core.responses import ApiResponse
from app.models.admin_action import AdminAction
from app.models.garage import GarageProfile
from app.models.garage_help import GarageHelpRequest
from app.models.payment import PaymentRecord
from app.models.push_help import PushHelpRequest
from app.models.user import User
from app.schemas.payment import PaymentDisputeCreate, PaymentDisputeResolution, PaymentSubmission

router = APIRouter(prefix="/payments", tags=["payments"])


def payment_data(item: PaymentRecord) -> dict:
    return {
        "id": str(item.id), "service_type": item.service_type, "request_id": str(item.request_id),
        "payer_user_id": str(item.payer_user_id), "payee_user_id": str(item.payee_user_id),
        "amount_inr": item.amount_inr, "upi_reference": item.upi_reference, "status": item.status,
        "dispute_reason": item.dispute_reason, "resolution_note": item.resolution_note,
        "payer_submitted_at": item.payer_submitted_at.isoformat() if item.payer_submitted_at else None,
        "payee_confirmed_at": item.payee_confirmed_at.isoformat() if item.payee_confirmed_at else None,
        "resolved_at": item.resolved_at.isoformat() if item.resolved_at else None,
    }


def completed_job(service_type: str, request_id: uuid.UUID, user: User, db: Session):
    if service_type == "push_help":
        job = db.get(PushHelpRequest, request_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Push Help request not found")
        if job.status != "completed" or job.rider_id != user.id or job.helper_id is None:
            raise HTTPException(status_code=409, detail="Only the rider can submit payment for a completed assigned job")
        return job, job.helper_id, job.offered_fare_inr
    if service_type == "garage_help":
        job = db.get(GarageHelpRequest, request_id)
        if job is None:
            raise HTTPException(status_code=404, detail="Garage Help request not found")
        garage = db.get(GarageProfile, job.garage_id)
        if job.status != "completed" or job.rider_id != user.id or garage is None:
            raise HTTPException(status_code=409, detail="Only the rider can submit payment for a completed garage job")
        return job, garage.owner_user_id, job.quote_amount_inr
    raise HTTPException(status_code=422, detail="service_type must be push_help or garage_help")


@router.post("/{service_type}/{request_id}/submit", response_model=ApiResponse[dict])
def submit_payment(service_type: str, request_id: uuid.UUID, payload: PaymentSubmission, user: User = Depends(current_user), db: Session = Depends(get_db)):
    job, payee_id, amount = completed_job(service_type, request_id, user, db)
    if amount is None or amount <= 0:
        raise HTTPException(status_code=409, detail="A valid agreed amount is not available for this job")
    existing = db.scalar(select(PaymentRecord).where(PaymentRecord.service_type == service_type, PaymentRecord.request_id == request_id))
    if existing:
        raise HTTPException(status_code=409, detail="A payment record already exists for this job")
    if payee_id == user.id:
        raise HTTPException(status_code=409, detail="Payer and payee cannot be the same account")
    item = PaymentRecord(service_type=service_type, request_id=request_id, payer_user_id=user.id, payee_user_id=payee_id, amount_inr=amount, upi_reference=payload.upi_reference.strip())
    db.add(item)
    db.commit()
    db.refresh(item)
    return ApiResponse(message="Payment marked as sent. The recipient must confirm receipt; this is not bank verification.", data=payment_data(item))


@router.post("/{payment_id}/confirm-receipt", response_model=ApiResponse[dict])
def confirm_receipt(payment_id: uuid.UUID, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = db.get(PaymentRecord, payment_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Payment record not found")
    if item.payee_user_id != user.id:
        raise HTTPException(status_code=403, detail="Only the payment recipient can confirm receipt")
    if item.status != "awaiting_confirmation":
        raise HTTPException(status_code=409, detail="This payment is not awaiting confirmation")
    item.status = "paid"
    item.payee_confirmed_at = datetime.now(timezone.utc)
    db.commit()
    db.refresh(item)
    return ApiResponse(message="Recipient confirmed receipt. This is a user attestation, not independent bank verification.", data=payment_data(item))


@router.post("/{payment_id}/dispute", response_model=ApiResponse[dict])
def dispute_payment(payment_id: uuid.UUID, payload: PaymentDisputeCreate, user: User = Depends(current_user), db: Session = Depends(get_db)):
    item = db.get(PaymentRecord, payment_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Payment record not found")
    if user.id not in (item.payer_user_id, item.payee_user_id):
        raise HTTPException(status_code=403, detail="Only payment participants can raise a dispute")
    if item.status not in ("awaiting_confirmation", "paid"):
        raise HTTPException(status_code=409, detail="This payment cannot be disputed in its current state")
    item.status = "disputed"
    item.dispute_reason = payload.reason.strip()
    db.commit()
    db.refresh(item)
    return ApiResponse(message="Payment dispute submitted for admin review", data=payment_data(item))


@router.get("/mine", response_model=ApiResponse[list[dict]])
def my_payments(user: User = Depends(current_user), db: Session = Depends(get_db)):
    items = db.scalars(select(PaymentRecord).where(
        (PaymentRecord.payer_user_id == user.id) | (PaymentRecord.payee_user_id == user.id)
    ).order_by(PaymentRecord.created_at.desc()).limit(100)).all()
    return ApiResponse(message="Payment history loaded", data=[payment_data(item) for item in items])


@router.get("/admin/disputes", response_model=ApiResponse[list[dict]])
def list_disputes(_: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    items = db.scalars(select(PaymentRecord).where(PaymentRecord.status == "disputed").order_by(PaymentRecord.created_at.asc()).limit(200)).all()
    return ApiResponse(message="Payment disputes loaded", data=[payment_data(item) for item in items])


@router.patch("/admin/{payment_id}/resolve", response_model=ApiResponse[dict])
def resolve_dispute(payment_id: uuid.UUID, payload: PaymentDisputeResolution, admin: User = Depends(require_roles("admin")), db: Session = Depends(get_db)):
    item = db.get(PaymentRecord, payment_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Payment record not found")
    if item.status != "disputed":
        raise HTTPException(status_code=409, detail="Only disputed payments can be resolved")
    item.status = {"mark_paid": "paid", "mark_unpaid": "unpaid", "dismiss": "dismissed"}[payload.outcome]
    item.resolution_note = payload.note.strip()
    item.resolved_by = admin.id
    item.resolved_at = datetime.now(timezone.utc)
    db.add(AdminAction(admin_user_id=admin.id, action_type="payment_dispute_resolved", target_type="payment_record", target_id=str(item.id), reason=payload.note.strip(), details={"outcome": payload.outcome, "status": item.status}))
    db.commit()
    db.refresh(item)
    return ApiResponse(message="Payment dispute resolution recorded", data=payment_data(item))
