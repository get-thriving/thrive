"""When to have a big plan done by."""

from typing import Literal

from jupiter.core.apps.initiatives.sub.measure.target.checkpoint_rules import (
    check_date_within,
)
from jupiter.framework.base.adate import ADate
from jupiter.framework.value import CompositeValue, value


@value
class InitiativeBigPlanTarget(CompositeValue):
    """When to have a big plan done by.

    Without a day it is the end of the initiative, and moves with it. It has no
    checkpoints, as a big plan has milestones of its own.
    """

    kind: Literal["big-plan"]
    date: ADate | None

    @staticmethod
    def new(date: ADate | None) -> "InitiativeBigPlanTarget":
        """Build a target."""
        return InitiativeBigPlanTarget(kind="big-plan", date=date)

    def check_within(self, start: ADate, end: ADate) -> None:
        """Check that it is inside an initiative from a day to another."""
        if self.date is not None:
            check_date_within(self.date, start, end)
