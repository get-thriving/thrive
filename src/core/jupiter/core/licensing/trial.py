"""When a trial ends."""

from typing import Final

from jupiter.framework.base.adate import ADate
from jupiter.framework.base.timestamp import Timestamp

TRIAL_DAYS: Final[int] = 30


def trial_ends_at(started_at: Timestamp, enforced_from: ADate | None) -> Timestamp:
    """When a trial that started at the given time ends.

    It lasts 30 days from the later of when it started and the day licensing is
    enforced from, if that is set. So everyone who was there before the switch
    gets their 30 days from the switch, and nobody has a trial that ran out
    before licensing was ever asked of them.

    A hosted trial starts when the user signed up. An instance's starts when its
    first user did.
    """
    start = started_at
    if enforced_from is not None:
        enforced_at = enforced_from.to_timestamp_at_start_of_day()
        if start < enforced_at:
            start = enforced_at
    return start.add_minutes(TRIAL_DAYS * 24 * 60)
