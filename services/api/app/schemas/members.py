from pydantic import BaseModel, Field


class HelperSettingsUpdate(BaseModel):
    enabled: bool
    licence_number: str | None = Field(default=None, min_length=5, max_length=80)
    vehicle_type: str | None = Field(default=None, pattern="^(scooter|motorbike|moped)$")
    vehicle_number: str | None = Field(default=None, min_length=4, max_length=20)
    radius_m: int = Field(default=1000, ge=500, le=2000)
    method: str = Field(default="hand_push", pattern="^(hand_push|ride_assisted)$")
    upi_id: str | None = Field(default=None, max_length=120)


class GarageRegistration(BaseModel):
    business_name: str = Field(min_length=2, max_length=160)
    contact_phone: str = Field(min_length=10, max_length=20)
    address: str = Field(min_length=8, max_length=500)
    pincode: str = Field(min_length=6, max_length=10)
    services: list[str] = Field(min_length=1, max_length=10)
    vehicle_types: list[str] = Field(min_length=1, max_length=5)


class GarageReview(BaseModel):
    decision: str = Field(pattern="^(verified|rejected|suspended)$")
    note: str | None = Field(default=None, max_length=500)
