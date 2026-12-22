from datetime import datetime, timedelta, timezone

from app.modules.push_help.matching import current_matching_radius, effective_request_status


def test_matching_radius_starts_at_one_kilometre():
    now = datetime.now(timezone.utc)
    assert current_matching_radius(now, now) == 1000


def test_matching_radius_expands_at_three_minutes():
    now = datetime.now(timezone.utc)
    assert current_matching_radius(now - timedelta(minutes=3), now) == 3000


def test_matching_radius_expands_to_five_kilometres_at_six_minutes():
    now = datetime.now(timezone.utc)
    assert current_matching_radius(now - timedelta(minutes=6), now) == 5000


def test_matching_radius_never_exceeds_five_kilometres():
    now = datetime.now(timezone.utc)
    assert current_matching_radius(now - timedelta(hours=1), now) == 5000


def test_open_request_is_reported_expired_after_deadline():
    now = datetime.now(timezone.utc)
    assert effective_request_status("open", now - timedelta(seconds=1), now) == "expired"


def test_accepted_request_is_not_expired_by_open_request_ttl():
    now = datetime.now(timezone.utc)
    assert effective_request_status("accepted", now - timedelta(hours=1), now) == "accepted"


def test_open_request_is_not_expired_before_deadline():
    now = datetime.now(timezone.utc)
    assert effective_request_status("open", now + timedelta(seconds=1), now) == "open"
