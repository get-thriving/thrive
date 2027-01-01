"""How many times to do a habit or chore."""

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
class InitiativeTimesTarget(CompositeValue):
    """How many times to do a habit or chore.

    The checkpoints are numbers of times since the start of the initiative.
    """

    kind: Literal["times"]
    checkpoints: list[InitiativeCheckpoint]

    def _validate(self) -> None:
        """Validate this value."""
        check_checkpoints(self.checkpoints)
        check_whole_numbers(self.checkpoints)

    @staticmethod
    def new(checkpoints: list[InitiativeCheckpoint]) -> "InitiativeTimesTarget":
        """Build a target."""
        return InitiativeTimesTarget(kind="times", checkpoints=checkpoints)

    def check_within(self, start: ADate, end: ADate) -> None:
        """Check that it is inside an initiative from a day to another."""
        check_checkpoints_within(self.checkpoints, start, end)
