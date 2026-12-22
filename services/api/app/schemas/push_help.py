from pydantic import BaseModel, Field


class LocationUpdate(BaseModel):
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)


class PushHelpCreate(BaseModel):
    issue_description: str = Field(min_length=5, max_length=500)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    location_label: str = Field(min_length=3, max_length=300)
    destination_label: str | None = Field(default=None, max_length=300)
    offered_fare_inr: int = Field(ge=50, le=10000)


class StatusUpdate(BaseModel):
    status: str = Field(pattern="^(arrived|in_progress|completed)$")


class CancelRequest(BaseModel):
    reason: str | None = Field(default=None, max_length=300)
