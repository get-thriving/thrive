"""A source of time that tests control."""

from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.time_provider import TimeProvider

# A Monday, so that tests about weeks start on a clean boundary.
DEFAULT_TEST_TIME = Timestamp.from_components(2026, 6, 15, 9, 0)


class FixedTimeProvider(TimeProvider):
    """A source of time that stands still until a test moves it."""

    _now: Timestamp

    def __init__(self, now: Timestamp = DEFAULT_TEST_TIME) -> None:
        """Constructor."""
        super().__init__()
        self._now = now

    def get_current_time(self) -> Timestamp:
        """The time the test set."""
        return self._now

    def set(self, now: Timestamp) -> None:
        """Move the time to a given moment."""
        self._now = now

    def advance(self, **delta: int) -> None:
        """Move the time forward, with the arguments of `pendulum.duration`."""
        self._now = Timestamp(self._now.the_ts.add(**delta))
