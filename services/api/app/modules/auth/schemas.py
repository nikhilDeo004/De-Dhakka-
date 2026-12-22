from pydantic import BaseModel, Field, field_validator
from app.modules.auth.models import UserRole

class OTPRequest(BaseModel):
    phone: str = Field(min_length=10, max_length=16)
    @field_validator("phone")
    @classmethod
    def clean_phone(cls, value: str) -> str:
        cleaned = "".join(ch for ch in value if ch.isdigit() or ch == "+")
        if len(cleaned.lstrip("+")) < 10:
            raise ValueError("Enter a valid phone number")
        return cleaned

class OTPVerify(BaseModel):
    phone: str
    code: str = Field(min_length=6, max_length=6)

class RegisterRequest(BaseModel):
    full_name: str = Field(min_length=2, max_length=100)
    phone: str
    role: UserRole = UserRole.RIDER
    upi_id: str | None = Field(default=None, max_length=120)
    language: str = "mix"

class GoogleLoginRequest(BaseModel):
    id_token: str

class RefreshRequest(BaseModel):
    refresh_token: str

class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=100)
    upi_id: str | None = Field(default=None, max_length=120)
    language: str | None = None

class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int

class UserOut(BaseModel):
    id: str
    full_name: str
    phone: str
    role: UserRole
    upi_id: str | None
    language: str
    is_verified: bool
    model_config = {"from_attributes": True}
