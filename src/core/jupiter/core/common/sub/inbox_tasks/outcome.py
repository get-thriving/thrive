"""How an inbox task turned out."""

from dataclasses import dataclass

from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.timestamp import Timestamp


@dataclass(frozen=True)
class InboxTaskOutcome:
    """Whose an inbox task is, when it was due, and when it was done, if it was.

    Just what it takes to count many tasks, without loading each in full.
    """

    owner: EntityLink
    due_date: ADate
    done_time: Timestamp | None
