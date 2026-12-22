import pytest
from pydantic import ValidationError

from app.schemas.payment import PaymentDisputeCreate, PaymentDisputeResolution, PaymentSubmission


def test_payment_submission_requires_upi_reference():
    with pytest.raises(ValidationError):
        PaymentSubmission(upi_reference="abc")


def test_payment_submission_trims_only_in_route_and_accepts_valid_reference():
    payload = PaymentSubmission(upi_reference="UPI12345678")
    assert payload.upi_reference == "UPI12345678"


def test_payment_dispute_requires_meaningful_reason():
    with pytest.raises(ValidationError):
        PaymentDisputeCreate(reason="too short")


def test_admin_resolution_only_accepts_supported_outcomes():
    assert PaymentDisputeResolution(outcome="mark_paid", note="Recipient confirmed bank credit").outcome == "mark_paid"
    with pytest.raises(ValidationError):
        PaymentDisputeResolution(outcome="refund", note="Unsupported outcome")
