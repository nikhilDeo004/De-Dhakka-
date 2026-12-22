from uuid import uuid4

from app.models.safety import SafetyIncident


def test_incident_review_fields_are_optional_before_admin_review():
    incident = SafetyIncident(reporter_user_id=uuid4(), incident_type="report", description="Unsafe conduct", status="open")

    assert incident.status == "open"
    assert incident.review_note is None
    assert incident.reviewed_by is None
    assert incident.reviewed_at is None


from app.models.admin_action import AdminAction
from app.schemas.admin import IncidentReview, MemberModeration


def test_admin_action_records_reason_and_target():
    admin_id = uuid4()
    action = AdminAction(
        admin_user_id=admin_id,
        action_type="member_status_changed",
        target_type="user",
        target_id=str(uuid4()),
        reason="Repeated unsafe behaviour",
        details={"is_active": False},
    )

    assert action.admin_user_id == admin_id
    assert action.reason == "Repeated unsafe behaviour"
    assert action.details == {"is_active": False}


def test_member_moderation_requires_reason():
    payload = MemberModeration(is_active=False, reason="Policy violation")
    assert payload.is_active is False
    assert payload.reason == "Policy violation"


def test_incident_review_accepts_supported_status():
    payload = IncidentReview(status="resolved", review_note="Contacted member and closed case")
    assert payload.status == "resolved"
