"""De-duplication of admin alerts.

The state machine reports `should_alert_admin=True` on *every* check while a
location keeps failing. Admins only need two messages per incident: one when
it starts failing persistently and one when it recovers.
"""

from __future__ import annotations

from enum import StrEnum

from app.domain.enums import LocationStatus

# Same threshold the state machine uses for `should_alert_admin`.
ALERT_FAILURE_THRESHOLD = 5

_RECOVERED_STATUSES = {
    LocationStatus.NO_SLOTS,
    LocationStatus.AVAILABLE,
    LocationStatus.POSSIBLY_AVAILABLE,
}


class AlertKind(StrEnum):
    FAILING = "failing"
    RECOVERED = "recovered"


class AdminAlertGate:
    """Tracks which locations already have an open alert (in memory)."""

    def __init__(self) -> None:
        self._open: set[int] = set()
        self._seen: set[int] = set()

    def observe_prior_state(
        self,
        location_id: int,
        *,
        current_status: str | None,
        consecutive_failed_checks: int,
    ) -> None:
        """Seed state from the DB the first time a location is checked.

        After a restart a location that was already in a persistent ERROR is
        treated as already alerted, so restarts do not re-send alerts.
        """
        if location_id in self._seen:
            return
        self._seen.add(location_id)
        if (
            current_status == LocationStatus.ERROR.value
            and consecutive_failed_checks >= ALERT_FAILURE_THRESHOLD
        ):
            self._open.add(location_id)

    def decide(
        self,
        location_id: int,
        *,
        should_alert_admin: bool,
        new_status: LocationStatus,
        consecutive_failed_checks: int,
    ) -> AlertKind | None:
        if should_alert_admin:
            if location_id in self._open:
                return None
            self._open.add(location_id)
            return AlertKind.FAILING
        if (
            location_id in self._open
            and new_status in _RECOVERED_STATUSES
            and consecutive_failed_checks == 0
        ):
            self._open.discard(location_id)
            return AlertKind.RECOVERED
        return None
