from pydantic import BaseModel, Field


class PaymentSubmission(BaseModel):
    upi_reference: str = Field(min_length=6, max_length=120)


class PaymentDisputeCreate(BaseModel):
    reason: str = Field(min_length=10, max_length=2000)


class PaymentDisputeResolution(BaseModel):
    outcome: str = Field(pattern="^(mark_paid|mark_unpaid|dismiss)$")
    note: str = Field(min_length=10, max_length=2000)
