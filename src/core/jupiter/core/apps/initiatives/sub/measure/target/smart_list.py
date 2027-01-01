"""How much of a smart list to have done."""

from typing import Literal

from jupiter.core.apps.initiatives.sub.measure.checkpoint import InitiativeCheckpoint
from jupiter.core.apps.initiatives.sub.measure.target.checkpoint_rules import (
    check_checkpoints,
    check_checkpoints_within,
    check_whole_numbers,
)
from jupiter.framework.base.adate import ADate
from jupiter.framework.value import CompositeValue, value


@value
class InitiativeSmartListTarget(CompositeValue):
    """How much of a smart list to have done.

    The checkpoints are percents of its items.
    """

    kind: Literal["smart-list"]
    checkpoints: list[InitiativeCheckpoint]

    def _validate(self) -> None:
        """Validate this value."""
        check_checkpoints(self.checkpoints)
        check_whole_numbers(self.checkpoints, most=100)

    @staticmethod
    def new(checkpoints: list[InitiativeCheckpoint]) -> "InitiativeSmartListTarget":
        """Build a target."""
        return InitiativeSmartListTarget(kind="smart-list", checkpoints=checkpoints)

    def check_within(self, start: ADate, end: ADate) -> None:
        """Check that it is inside an initiative from a day to another."""
        check_checkpoints_within(self.checkpoints, start, end)
