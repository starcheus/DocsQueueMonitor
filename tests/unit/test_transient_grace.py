from datetime import UTC, datetime

from app.domain.entities import CheckResult
from app.domain.enums import CheckerType, CheckOutcome, LocationStatus
from app.monitoring.state_machine import TRANSIENT_FAILURE_GRACE, AvailabilityStateMachine


def _r(outcome: CheckOutcome, reason: str = "x") -> CheckResult:
    return CheckResult(
        outcome=outcome,
        checker_type=CheckerType.BROWSER,
        reason=reason,
        checked_at=datetime.now(UTC),
    )


def test_single_timeout_keeps_no_slots_and_then_notifies() -> None:
    sm = AvailabilityStateMachine()
    d = sm.transition(
        current_status=LocationStatus.NO_SLOTS,
        consecutive_available_checks=0,
        consecutive_failed_checks=0,
        result=_r(CheckOutcome.TIMEOUT),
        armed_from_no_slots=True,
    )
    assert d.new_status == LocationStatus.NO_SLOTS
    assert d.consecutive_failed_checks == 1
    d2 = sm.transition(
        current_status=d.new_status,
        consecutive_available_checks=0,
        consecutive_failed_checks=d.consecutive_failed_checks,
        result=_r(CheckOutcome.AVAILABLE),
        armed_from_no_slots=True,
    )
    assert d2.should_notify_subscribers


def test_persistent_failures_become_error() -> None:
    sm = AvailabilityStateMachine()
    d = sm.transition(
        current_status=LocationStatus.NO_SLOTS,
        consecutive_available_checks=0,
        consecutive_failed_checks=TRANSIENT_FAILURE_GRACE - 1,
        result=_r(CheckOutcome.TIMEOUT),
        armed_from_no_slots=True,
    )
    assert d.new_status == LocationStatus.ERROR
