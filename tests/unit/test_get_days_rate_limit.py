from datetime import UTC, datetime, timedelta

from app.domain.entities import CheckResult
from app.domain.enums import CheckerType, CheckOutcome, LocationStatus
from app.monitoring.checkers.browser import (
    DEFAULT_RETRY_AFTER_SECONDS,
    GET_DAYS_RATE_LIMITED,
    _parse_retry_after,
)
from app.monitoring.service import should_check_location
from app.monitoring.state_machine import AvailabilityStateMachine


def _rate_limited() -> CheckResult:
    return CheckResult(
        outcome=CheckOutcome.PAGE_UNAVAILABLE,
        checker_type=CheckerType.BROWSER,
        reason=GET_DAYS_RATE_LIMITED,
        checked_at=datetime.now(UTC),
    )


def test_get_days_429_keeps_status_and_does_not_count_failure() -> None:
    sm = AvailabilityStateMachine()
    d = sm.transition(
        current_status=LocationStatus.NO_SLOTS,
        consecutive_available_checks=0,
        consecutive_failed_checks=4,
        result=_rate_limited(),
        armed_from_no_slots=True,
    )
    assert d.new_status == LocationStatus.NO_SLOTS
    assert d.consecutive_failed_checks == 4
    assert d.should_alert_admin is False
    assert d.should_notify_subscribers is False


def test_blocked_city_is_skipped_until_retry_after() -> None:
    now = datetime.now(UTC)
    kwargs = dict(
        has_subscribers=True,
        last_checked_at=now - timedelta(minutes=3),
        now=now,
        unsubscribed_interval_seconds=3600,
    )
    assert should_check_location(**kwargs, blocked_until=now + timedelta(minutes=7)) is False
    assert should_check_location(**kwargs, blocked_until=now - timedelta(seconds=1)) is True
    assert should_check_location(**kwargs) is True


def test_parse_retry_after() -> None:
    assert _parse_retry_after("600") == 600
    assert _parse_retry_after(None) == DEFAULT_RETRY_AFTER_SECONDS
    assert _parse_retry_after("soon") == DEFAULT_RETRY_AFTER_SECONDS
    assert _parse_retry_after("5") == 60
    assert _parse_retry_after("99999") == 3600
