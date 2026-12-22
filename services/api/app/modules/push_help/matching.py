from datetime import datetime

INITIAL_MATCH_RADIUS_M = 1000
EXPANDED_MATCH_RADIUS_M = 3000
MAX_MATCH_RADIUS_M = 5000


def current_matching_radius(created_at: datetime | None, now: datetime) -> int:
    """Return the staged matching radius for an open request."""
    elapsed_minutes = max(0, (now - created_at).total_seconds() / 60) if created_at else 0
    if elapsed_minutes >= 6:
        return MAX_MATCH_RADIUS_M
    if elapsed_minutes >= 3:
        return EXPANDED_MATCH_RADIUS_M
    return INITIAL_MATCH_RADIUS_M


def effective_request_status(status: str, expires_at: datetime, now: datetime) -> str:
    """Expose overdue open requests as expired without requiring a cleanup worker."""
    if status == "open" and expires_at <= now:
        return "expired"
    return status
