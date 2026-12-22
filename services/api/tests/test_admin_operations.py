from uuid import uuid4

from app.models.safety import SafetyIncident


def test_incident_review_fields_are_optional_before_admin_review():
    incident = SafetyIncident(reporter_user_id=uuid4(), incident_type="report", description="Unsafe conduct")

    assert incident.status == "open"
    assert incident.review_note is None
    assert incident.reviewed_by is None
    assert incident.reviewed_at is None
