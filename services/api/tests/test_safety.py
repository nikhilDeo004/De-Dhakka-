from unittest.mock import Mock
from uuid import uuid4

from app.models.safety import EmergencyContact, SafetyIncident


def test_emergency_contact_model_keeps_owner_and_phone():
    owner_id = uuid4()
    contact = EmergencyContact(user_id=owner_id, name="Asha", phone="+919876543210", relationship="Sibling")

    assert contact.user_id == owner_id
    assert contact.phone == "+919876543210"


def test_safety_incident_captures_contact_snapshot():
    owner_id = uuid4()
    snapshot = [{"name": "Asha", "phone": "+919876543210"}]
    incident = SafetyIncident(reporter_user_id=owner_id, incident_type="sos", contact_snapshot=snapshot, status="open")

    assert incident.reporter_user_id == owner_id
    assert incident.contact_snapshot == snapshot
    assert incident.status == "open"
