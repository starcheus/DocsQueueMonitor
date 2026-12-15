import random

from app.monitoring.scheduler import MAX_BLOCKED_BACKOFF_SECONDS, compute_cycle_delay
from app.monitoring.service import is_bot_wall


def test_delay_varies_and_stays_in_range() -> None:
    rng = random.Random(1)
    vals = [
        compute_cycle_delay(
            base_seconds=150, jitter_seconds=30, blocked_streak=0, cycle_failed=False, rng=rng
        )
        for _ in range(50)
    ]
    assert len({round(v) for v in vals}) > 10
    assert all(105 <= v <= 240 for v in vals)


def test_blocked_backoff_grows_and_caps() -> None:
    rng = random.Random(2)
    d1 = compute_cycle_delay(
        base_seconds=150, jitter_seconds=0, blocked_streak=1, cycle_failed=False, rng=rng
    )
    d5 = compute_cycle_delay(
        base_seconds=150, jitter_seconds=0, blocked_streak=5, cycle_failed=False, rng=rng
    )
    assert d1 >= 240
    assert d5 <= MAX_BLOCKED_BACKOFF_SECONDS * 1.2 + 1
    assert d5 >= MAX_BLOCKED_BACKOFF_SECONDS * 0.8


def test_is_bot_wall() -> None:
    assert is_bot_wall("unrecognized_page")
    assert is_bot_wall("http_403")
    assert not is_bot_wall(None)
    assert not is_bot_wall("no_slots_marker")
