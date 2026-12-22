from pydantic import BaseModel, Field


class GarageHelpCreate(BaseModel):
    garage_id: str = Field(min_length=36, max_length=36)
    issue_description: str = Field(min_length=5, max_length=500)
    service_requested: str = Field(min_length=2, max_length=60)
    vehicle_type: str = Field(pattern="^(scooter|motorbike|moped)$")
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    location_label: str = Field(min_length=3, max_length=300)


class GarageQuote(BaseModel):
    amount_inr: int = Field(ge=1, le=100000)
    note: str | None = Field(default=None, max_length=500)


class GarageDecision(BaseModel):
    decision: str = Field(pattern="^(approve|decline)$")
    reason: str | None = Field(default=None, max_length=300)


class GarageJobStatus(BaseModel):
    status: str = Field(pattern="^(in_progress|completed)$")


class GarageCancel(BaseModel):
    reason: str | None = Field(default=None, max_length=300)
