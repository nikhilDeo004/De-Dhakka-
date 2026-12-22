from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.modules.garage_help.router import distance_m
from app.schemas.garage_help import GarageHelpCreate, GarageQuote


def test_distance_is_zero_for_same_coordinates():
    assert distance_m(18.5204, 73.8567, 18.5204, 73.8567) == pytest.approx(0)


def test_distance_is_symmetric():
    forward = distance_m(18.5204, 73.8567, 18.5310, 73.8650)
    reverse = distance_m(18.5310, 73.8650, 18.5204, 73.8567)
    assert forward == pytest.approx(reverse)


def test_garage_registration_coordinates_must_be_paired():
    from app.schemas.members import GarageRegistration

    with pytest.raises(ValidationError):
        GarageRegistration(
            business_name="Test Garage",
            contact_phone="9876543210",
            address="A sufficiently long address",
            pincode="411001",
            latitude=18.52,
            services=["puncture"],
            vehicle_types=["motorbike"],
        )


def test_garage_quote_requires_positive_amount():
    with pytest.raises(ValidationError):
        GarageQuote(amount_inr=0)


def test_garage_request_rejects_invalid_vehicle_type():
    with pytest.raises(ValidationError):
        GarageHelpCreate(
            garage_id=str(uuid4()),
            issue_description="Bike has a flat tyre",
            service_requested="puncture",
            vehicle_type="car",
            latitude=18.52,
            longitude=73.85,
            location_label="FC Road, Pune",
        )
