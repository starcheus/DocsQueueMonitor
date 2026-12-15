"""Shared monitoring runtime state (heartbeat for healthchecks)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class MonitoringRuntimeState:
    last_cycle_finished_at: datetime | None = None
    last_successful_check_at: datetime | None = None
    last_cycle_error: str | None = None
    cycles_completed: int = 0
    # slug -> armed_from_no_slots
    armed_from_no_slots: dict[str, bool] = field(default_factory=dict)
    # Global Cloudflare throttle: skip all checks until this UTC time.
    rate_limited_until: datetime | None = None
    # Checks in the current cycle that got a real page (not a bot wall).
    cycle_page_ok: int = 0
    cycle_checks: int = 0
    # Consecutive cycles where every check hit a bot wall.
    blocked_cycle_streak: int = 0
