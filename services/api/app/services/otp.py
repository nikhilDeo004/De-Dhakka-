import secrets
from datetime import datetime, timedelta, timezone

from app.core.config import settings


class OTPDelivery:
    def send(self, phone: str, code: str) -> None:
        # Production SMS provider integration is deliberately required before launch.
        if settings.app_env == "production":
            raise RuntimeError("SMS provider is not configured")
        print(f"[DEV ONLY] De Dhakka OTP for {phone}: {code}")


def generate_otp() -> str:
    return f"{secrets.randbelow(1_000_000):06d}"


def otp_expiry() -> datetime:
    return datetime.now(timezone.utc) + timedelta(minutes=settings.otp_expiry_minutes)
