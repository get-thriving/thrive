"""A checkpoint on the way to a target of an initiative."""

from jupiter.framework.base.adate import ADate
from jupiter.framework.value import CompositeValue, value


@value
class InitiativeCheckpoint(CompositeValue):
    """A value to have, and the day to have it by.

    Without a day it is the end of the initiative, and moves with it.
    """

    value: float
    date: ADate | None
