from pydantic import BaseModel, Field


class OTPRequest(BaseModel):
    phone: str = Field(min_length=10, max_length=20)


class OTPVerify(BaseModel):
    phone: str = Field(min_length=10, max_length=20)
    code: str = Field(min_length=4, max_length=8)
    full_name: str = Field(min_length=2, max_length=120)
    upi_id: str | None = Field(default=None, max_length=120)
    language: str = Field(default="mix", pattern="^(mix|en)$")


class GoogleLogin(BaseModel):
    credential: str = Field(min_length=20)


class RefreshRequest(BaseModel):
    refresh_token: str


class ProfileUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=2, max_length=120)
    upi_id: str | None = Field(default=None, max_length=120)
    language: str | None = Field(default=None, pattern="^(mix|en)$")


class UserPublic(BaseModel):
    id: str
    phone: str | None
    email: str | None
    full_name: str
    upi_id: str | None
    role: str
    language: str
    phone_verified: bool


class TokenPair(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int
