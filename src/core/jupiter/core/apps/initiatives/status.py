"""The status of an initiative."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class InitiativeStatus(EnumValue):
    """The status of an initiative, which only its user changes."""

    NOT_STARTED = "not-started"
    IN_PROGRESS = "in-progress"
    FINISHED = "finished"

    @property
    def is_started(self) -> bool:
        """Whether the initiative was started, and maybe finished since."""
        return self != InitiativeStatus.NOT_STARTED

    @property
    def is_finished(self) -> bool:
        """Whether the initiative is over, with its targets reached or not."""
        return self == InitiativeStatus.FINISHED
