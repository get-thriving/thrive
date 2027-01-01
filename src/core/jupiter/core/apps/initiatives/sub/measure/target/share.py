"""How often to do a habit or chore, of the times it is due."""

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
class InitiativeShareTarget(CompositeValue):
    """How often to do a habit or chore, of the times it is due.

    The checkpoints are percents, each of the stretch since the one before.
    """

    kind: Literal["share"]
    checkpoints: list[InitiativeCheckpoint]

    def _validate(self) -> None:
        """Validate this value."""
        check_checkpoints(self.checkpoints)
        check_whole_numbers(self.checkpoints, most=100)

    @staticmethod
    def new(checkpoints: list[InitiativeCheckpoint]) -> "InitiativeShareTarget":
        """Build a target."""
        return InitiativeShareTarget(kind="share", checkpoints=checkpoints)

    def check_within(self, start: ADate, end: ADate) -> None:
        """Check that it is inside an initiative from a day to another."""
        check_checkpoints_within(self.checkpoints, start, end)
