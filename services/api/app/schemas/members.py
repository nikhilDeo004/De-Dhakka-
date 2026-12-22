from pydantic import BaseModel, Field, model_validator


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
    latitude: float | None = Field(default=None, ge=-90, le=90)
    longitude: float | None = Field(default=None, ge=-180, le=180)
    service_radius_m: int = Field(default=5000, ge=500, le=30000)
    services: list[str] = Field(min_length=1, max_length=10)
    vehicle_types: list[str] = Field(min_length=1, max_length=5)

    @model_validator(mode="after")
    def coordinates_must_be_paired(self):
        if (self.latitude is None) != (self.longitude is None):
            raise ValueError("Latitude and longitude must be provided together")
        return self


class GarageReview(BaseModel):
    decision: str = Field(pattern="^(verified|rejected|suspended)$")
    note: str | None = Field(default=None, max_length=500)
