"""Orchestrates location checks, state transitions, and notify decisions."""

from __future__ import annotations

import asyncio
import random
from datetime import UTC, datetime

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker

from app.config import Settings
from app.database.models import CheckEvent, Location
from app.database.repositories import LocationRepository
from app.domain.enums import LocationStatus
from app.logging import get_logger
from app.monitoring.alerts import AdminAlertGate
from app.monitoring.checkers.registry import CheckerRegistry
from app.monitoring.runtime import MonitoringRuntimeState
from app.monitoring.state_machine import RATE_LIMIT_REASONS, AvailabilityStateMachine

log = get_logger(__name__)


def is_bot_wall(reason: str | None) -> bool:
    """True when the check never reached the real queue page."""
    if not reason:
        return False
    return reason == "unrecognized_page" or reason.startswith("http_4") or "captcha" in reason


def should_check_location(
    *,
    has_subscribers: bool,
    last_checked_at: datetime | None,
    last_error: str | None = None,
    now: datetime,
    unsubscribed_interval_seconds: int,
    rate_limit_backoff_seconds: int = 0,
    blocked_until: datetime | None = None,
) -> bool:
    """Subscribed cities every cycle; others at most once per idle interval."""
    if blocked_until is not None and now < blocked_until:
        return False
    if last_checked_at is None:
        return True
    checked = (
        last_checked_at
        if last_checked_at.tzinfo is not None
        else last_checked_at.replace(tzinfo=UTC)
    )
    elapsed = (now - checked).total_seconds()
    if (
        rate_limit_backoff_seconds > 0
        and last_error == "http_429_rate_limited"
        and elapsed < rate_limit_backoff_seconds
    ):
        return False
    if has_subscribers:
        return True
    return elapsed >= unsubscribed_interval_seconds


class MonitoringService:
    def __init__(
        self,
        *,
        session_factory: async_sessionmaker[AsyncSession],
        checkers: CheckerRegistry,
        state_machine: AvailabilityStateMachine,
        settings: Settings,
        runtime: MonitoringRuntimeState,
        on_available: object | None = None,
        on_admin_alert: object | None = None,
    ) -> None:
        self._session_factory = session_factory
        self._checkers = checkers
        self._state_machine = state_machine
        self._settings = settings
        self._runtime = runtime
        self._on_available = on_available
        self._on_admin_alert = on_admin_alert
        # cooldown tracking: location_id -> last notify timestamp
        self._last_notify_at: dict[int, datetime] = {}
        self._alert_gate = AdminAlertGate()
        # Per-location pause after a 429 on the dates request (Retry-After).
        self._blocked_until: dict[int, datetime] = {}

    async def check_location(self, location_id: int) -> None:
        async with self._session_factory() as session:
            location = await session.get(Location, location_id)
            if location is None or not location.is_active:
                return

            self._alert_gate.observe_prior_state(
                location.id,
                current_status=location.current_status,
                consecutive_failed_checks=location.consecutive_failed_checks or 0,
            )
            checker = self._checkers.get(location)
            result = await checker.check(location)  # type: ignore[attr-defined]
            self._runtime.cycle_checks += 1
            if not is_bot_wall(result.reason):
                self._runtime.cycle_page_ok += 1

            current = LocationStatus(location.current_status)
            if (
                result.reason in RATE_LIMIT_REASONS
                and current == LocationStatus.ERROR
            ):
                if location.previous_status in {
                    LocationStatus.NO_SLOTS.value,
                    LocationStatus.POSSIBLY_AVAILABLE.value,
                    LocationStatus.AVAILABLE.value,
                }:
                    # Recover from a previously latched ERROR: on transient 429,
                    # preserve the last non-error status instead of keeping ERROR.
                    current = LocationStatus(location.previous_status)
                else:
                    # If history is already latched in ERROR, degrade to UNKNOWN
                    # so temporary throttling is not shown as hard failure.
                    current = LocationStatus.UNKNOWN
            armed = self._runtime.armed_from_no_slots.get(location.slug, False)
            if current == LocationStatus.NO_SLOTS:
                armed = True
                self._runtime.armed_from_no_slots[location.slug] = True
            if current in {LocationStatus.UNKNOWN, LocationStatus.ERROR, LocationStatus.DISABLED}:
                armed = False
                self._runtime.armed_from_no_slots[location.slug] = False

            decision = self._state_machine.transition(
                current_status=current,
                consecutive_available_checks=location.consecutive_available_checks,
                consecutive_failed_checks=location.consecutive_failed_checks,
                result=result,
                armed_from_no_slots=armed,
            )

            if decision.new_status == LocationStatus.NO_SLOTS:
                self._runtime.armed_from_no_slots[location.slug] = True
            elif decision.new_status in {
                LocationStatus.UNKNOWN,
                LocationStatus.ERROR,
                LocationStatus.DISABLED,
            }:
                self._runtime.armed_from_no_slots[location.slug] = False

            now = datetime.now(UTC)
            session.add(
                CheckEvent(
                    location_id=location.id,
                    status=decision.new_status.value,
                    response_status=result.response_status,
                    response_time_ms=result.response_time_ms,
                    response_hash=result.response_hash,
                    final_url=result.final_url,
                    checker_type=result.checker_type.value,
                    reason=decision.reason or result.reason,
                    created_at=now,
                ),
            )

            location.previous_status = location.current_status
            location.current_status = decision.new_status.value
            location.consecutive_available_checks = decision.consecutive_available_checks
            location.consecutive_failed_checks = decision.consecutive_failed_checks
            location.last_checked_at = now
            if result.reason == "http_429_rate_limited":
                # Keep cooldown signal even when status is preserved on 429.
                location.last_error = "http_429_rate_limited"
                backoff = self._settings.rate_limit_backoff_seconds
                if backoff > 0:
                    from datetime import timedelta

                    until = now + timedelta(seconds=backoff)
                    prev = self._runtime.rate_limited_until
                    if prev is None or until > prev:
                        self._runtime.rate_limited_until = until
                        log.warning(
                            "global_rate_limit_backoff",
                            slug=location.slug,
                            until=until.isoformat(),
                            backoff_seconds=backoff,
                        )
            elif result.reason == "get_days_rate_limited":
                # Only this subdomain is throttled: pause just this city.
                location.last_error = result.reason
                retry_after = (result.details or {}).get("retry_after_seconds") or 600
                from datetime import timedelta

                until = now + timedelta(seconds=int(retry_after))
                self._blocked_until[location.id] = until
                log.warning(
                    "location_rate_limit_backoff",
                    slug=location.slug,
                    until=until.isoformat(),
                    retry_after_seconds=int(retry_after),
                )
            elif decision.new_status == LocationStatus.ERROR:
                location.last_error = decision.reason
            else:
                location.last_error = None
            if decision.new_status not in {LocationStatus.ERROR, LocationStatus.UNKNOWN}:
                location.last_success_at = now
                self._runtime.last_successful_check_at = now
            if location.previous_status != location.current_status:
                location.last_status_changed_at = now
            if decision.new_status == LocationStatus.AVAILABLE:
                location.last_available_at = now
                dates = result.details.get("available_dates") if result.details else None
                if isinstance(dates, list) and dates:
                    location.last_available_dates = [str(item) for item in dates]

            await session.commit()

            log.info(
                "location_checked",
                slug=location.slug,
                outcome=result.outcome.value,
                status=decision.new_status.value,
                notify=decision.should_notify_subscribers,
                reason=decision.reason,
            )

            if decision.should_notify_subscribers and self._on_available is not None:
                if self._cooldown_allows(location.id, now):
                    self._last_notify_at[location.id] = now
                    await self._on_available(location.id)  # type: ignore[operator]
                else:
                    log.info("notify_skipped_cooldown", slug=location.slug)

            alert = self._alert_gate.decide(
                location.id,
                should_alert_admin=decision.should_alert_admin,
                new_status=decision.new_status,
                consecutive_failed_checks=decision.consecutive_failed_checks,
            )
            if alert is not None and self._on_admin_alert is not None:
                await self._on_admin_alert(  # type: ignore[operator]
                    kind=alert,
                    location_id=location.id,
                    location_name=location.display_name,
                    reason=decision.reason,
                    failed_checks=decision.consecutive_failed_checks,
                )

    async def check_all_active(self) -> int:
        now = datetime.now(UTC)
        limited_until = self._runtime.rate_limited_until
        if limited_until is not None:
            until = (
                limited_until
                if limited_until.tzinfo is not None
                else limited_until.replace(tzinfo=UTC)
            )
            if now < until:
                remaining = int((until - now).total_seconds())
                log.info(
                    "monitoring_cycle_skipped_rate_limit",
                    remaining_seconds=remaining,
                    until=until.isoformat(),
                )
                return 0
            self._runtime.rate_limited_until = None

        async with self._session_factory() as session:
            repo = LocationRepository(session)
            locations = await repo.list_active()
            subscribed = await repo.list_location_ids_with_active_subscribers()
            idle = self._settings.unsubscribed_check_interval_seconds
            # Prefer subscribed cities first so Prague is checked before idle probes.
            due = [
                loc
                for loc in locations
                if should_check_location(
                    has_subscribers=loc.id in subscribed,
                    last_checked_at=loc.last_checked_at,
                    last_error=loc.last_error,
                    now=now,
                    unsubscribed_interval_seconds=int(idle * random.uniform(0.75, 1.3)),
                    rate_limit_backoff_seconds=self._settings.rate_limit_backoff_seconds,
                    blocked_until=self._blocked_until.get(loc.id),
                )
            ]
            # Random order within each group so requests don't follow a fixed pattern.
            random.shuffle(due)
            due.sort(key=lambda loc: 0 if loc.id in subscribed else 1)
            ids = [loc.id for loc in due]
            log.info(
                "monitoring_cycle_plan",
                total_active=len(locations),
                to_check=len(ids),
                subscribed=len(subscribed),
            )

        self._runtime.cycle_page_ok = 0
        self._runtime.cycle_checks = 0
        delay = self._settings.inter_check_delay_seconds
        for index, location_id in enumerate(ids):
            if index > 0 and delay > 0:
                # Abort remaining cities if a previous check armed global backoff.
                limited_until = self._runtime.rate_limited_until
                if limited_until is not None:
                    until = (
                        limited_until
                        if limited_until.tzinfo is not None
                        else limited_until.replace(tzinfo=UTC)
                    )
                    if datetime.now(UTC) < until:
                        log.info(
                            "monitoring_cycle_aborted_rate_limit",
                            checked=index,
                            remaining=len(ids) - index,
                        )
                        break
                await asyncio.sleep(delay * random.uniform(0.6, 1.8))
            try:
                await self.check_location(location_id)
            except Exception as exc:
                log.error(
                    "location_check_failed",
                    location_id=location_id,
                    error=repr(exc),
                )
        return len(ids)

    def _cooldown_allows(self, location_id: int, now: datetime) -> bool:
        last = self._last_notify_at.get(location_id)
        if last is None:
            return True
        return (now - last).total_seconds() >= self._settings.notification_cooldown_seconds
