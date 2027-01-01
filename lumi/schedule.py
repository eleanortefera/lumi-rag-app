"""When to ask a question again. Each right answer moves it one step further away; a wrong one brings it back."""

from datetime import UTC, datetime, timedelta

STEPS = (
    timedelta(minutes=10),
    timedelta(days=1),
    timedelta(days=3),
    timedelta(days=7),
    timedelta(days=16),
    timedelta(days=35),
)


def next_review(step: int, was_right: bool, now: datetime | None = None) -> tuple[int, datetime]:
    """The new step, and the moment the question comes back."""
    now = now or datetime.now(UTC)
    new_step = min(max(step, 0) + 1, len(STEPS) - 1) if was_right else 0
    return new_step, now + STEPS[new_step]
