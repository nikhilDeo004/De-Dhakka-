from pydantic import BaseModel, Field


class IncidentReview(BaseModel):
    status: str
    review_note: str | None = Field(default=None, max_length=1000)


class MemberModeration(BaseModel):
    is_active: bool
    reason: str = Field(min_length=5, max_length=500)
