"""The checkpoints of a target with their days filled in."""

from dataclasses import dataclass

from jupiter.core.apps.initiatives.sub.measure.checkpoint import InitiativeCheckpoint
from jupiter.framework.base.adate import ADate


@dataclass(frozen=True)
class DatedCheckpoint:
    """A checkpoint whose day is known."""

    value: float
    date: ADate


def resolve_checkpoints(
    checkpoints: list[InitiativeCheckpoint], end: ADate
) -> list[DatedCheckpoint]:
    """Give the checkpoint without a day the end of the initiative."""
    return [DatedCheckpoint(c.value, c.date or end) for c in checkpoints]
