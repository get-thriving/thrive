"""Where a metric should get to."""

from typing import Literal

from jupiter.core.apps.initiatives.sub.measure.checkpoint import InitiativeCheckpoint
from jupiter.core.apps.initiatives.sub.measure.target.checkpoint_rules import (
    check_checkpoints,
    check_checkpoints_within,
    check_date_within,
)
from jupiter.core.apps.initiatives.sub.measure.target.side import InitiativeTargetSide
from jupiter.framework.base.adate import ADate
from jupiter.framework.errors import InputValidationError
from jupiter.framework.value import CompositeValue, value


@value
class InitiativeMetricTarget(CompositeValue):
    """Where a metric should get to.

    The checkpoints are values of the metric. The last one can be one to hold for
    some months, once it is reached.
    """

    kind: Literal["metric"]
    side: InitiativeTargetSide
    checkpoints: list[InitiativeCheckpoint]
    hold_for_months: int | None

    def _validate(self) -> None:
        """Validate this value."""
        check_checkpoints(self.checkpoints, self.side)
        if self.hold_for_months is not None and self.hold_for_months < 1:
            raise InputValidationError("A value is held for at least a month")

    @staticmethod
    def new(
        side: InitiativeTargetSide,
        checkpoints: list[InitiativeCheckpoint],
        hold_for_months: int | None = None,
    ) -> "InitiativeMetricTarget":
        """Build a target."""
        return InitiativeMetricTarget(
            kind="metric",
            side=side,
            checkpoints=checkpoints,
            hold_for_months=hold_for_months,
        )

    def check_within(self, start: ADate, end: ADate) -> None:
        """Check that it is inside an initiative from a day to another."""
        check_checkpoints_within(self.checkpoints, start, end)
        if self.hold_for_months is not None:
            reached_by = self.checkpoints[-1].date or end
            check_date_within(reached_by.add_months(self.hold_for_months), start, end)
