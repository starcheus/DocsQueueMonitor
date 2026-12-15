from app.domain.enums import LocationStatus
from app.monitoring.alerts import AdminAlertGate, AlertKind


def _fail(gate: AdminAlertGate, n: int) -> AlertKind | None:
    return gate.decide(
        1, should_alert_admin=True, new_status=LocationStatus.ERROR, consecutive_failed_checks=n
    )


def _ok(gate: AdminAlertGate) -> AlertKind | None:
    return gate.decide(
        1, should_alert_admin=False, new_status=LocationStatus.NO_SLOTS, consecutive_failed_checks=0
    )


def test_persistent_failure_alerts_once_then_recovers_once() -> None:
    gate = AdminAlertGate()
    gate.observe_prior_state(1, current_status="no_slots", consecutive_failed_checks=0)
    assert _fail(gate, 5) == AlertKind.FAILING
    assert [_fail(gate, n) for n in range(6, 50)] == [None] * 44
    assert _ok(gate) == AlertKind.RECOVERED
    assert _ok(gate) is None


def test_unknown_in_between_does_not_close_or_reopen_alert() -> None:
    gate = AdminAlertGate()
    assert _fail(gate, 5) == AlertKind.FAILING
    assert (
        gate.decide(
            1,
            should_alert_admin=False,
            new_status=LocationStatus.UNKNOWN,
            consecutive_failed_checks=6,
        )
        is None
    )
    assert _fail(gate, 7) is None


def test_restart_with_existing_error_does_not_realert() -> None:
    gate = AdminAlertGate()
    gate.observe_prior_state(1, current_status="error", consecutive_failed_checks=93)
    assert _fail(gate, 94) is None
    assert _ok(gate) == AlertKind.RECOVERED


def test_no_recovery_message_without_prior_alert() -> None:
    gate = AdminAlertGate()
    gate.observe_prior_state(1, current_status="error", consecutive_failed_checks=2)
    assert _ok(gate) is None


def test_new_incident_after_recovery_alerts_again() -> None:
    gate = AdminAlertGate()
    assert _fail(gate, 5) == AlertKind.FAILING
    assert _ok(gate) == AlertKind.RECOVERED
    assert _fail(gate, 5) == AlertKind.FAILING
