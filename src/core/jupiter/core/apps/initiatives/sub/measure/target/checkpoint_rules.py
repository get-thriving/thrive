"""The rules the checkpoints of every kind of target follow."""

import itertools
import math

from jupiter.core.apps.initiatives.sub.measure.checkpoint import InitiativeCheckpoint
from jupiter.core.apps.initiatives.sub.measure.target.side import InitiativeTargetSide
from jupiter.framework.base.adate import ADate
from jupiter.framework.errors import InputValidationError


def check_checkpoints(
    checkpoints: list[InitiativeCheckpoint],
    side: InitiativeTargetSide = InitiativeTargetSide.AT_LEAST,
) -> None:
    """Check that there are some, and that they only go forward."""
    if not checkpoints:
        raise InputValidationError("A target needs at least one checkpoint")
    for checkpoint in checkpoints:
        if not math.isfinite(checkpoint.value):
            raise InputValidationError("The value of a checkpoint should be a number")
    for before, after in itertools.pairwise(checkpoints):
        if before.date is None:
            raise InputValidationError("Only the last checkpoint can have no date")
        if after.date is not None and after.date <= before.date:
            raise InputValidationError(
                f"The checkpoint by {after.date} should be after the one by {before.date}"
            )
        if not side.is_met(after.value, before.value):
            raise InputValidationError(
                f"The checkpoints should not go back, from {before.value:g} to {after.value:g}"
            )


def check_whole_numbers(
    checkpoints: list[InitiativeCheckpoint], most: int | None = None
) -> None:
    """Check that the values are whole numbers from 1 to the most there can be."""
    for checkpoint in checkpoints:
        if (
            checkpoint.value < 1
            or not float(checkpoint.value).is_integer()
            or (most is not None and checkpoint.value > most)
        ):
            raise InputValidationError(
                f"Expected a whole number of at least 1 but was {checkpoint.value:g}"
                if most is None
                else f"Expected a whole number from 1 to {most} but was {checkpoint.value:g}"
            )


def check_date_within(date: ADate, start: ADate, end: ADate) -> None:
    """Check that a date is in the initiative, from its first day to its last."""
    if not start <= date <= end:
        raise InputValidationError(
            f"The date {date} should be in the initiative, from {start} to {end}"
        )


def check_checkpoints_within(
    checkpoints: list[InitiativeCheckpoint], start: ADate, end: ADate
) -> None:
    """Check that every checkpoint is in the initiative."""
    for checkpoint in checkpoints:
        if checkpoint.date is not None:
            check_date_within(checkpoint.date, start, end)
    if len(checkpoints) > 1 and checkpoints[-1].date is None:
        # The one before always has a date, and nothing comes after the end.
        if checkpoints[-2].date == end:
            raise InputValidationError(
                f"Only one checkpoint can be at the end of the initiative, {end}"
            )
