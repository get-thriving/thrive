"""The side of a value to be on."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class InitiativeTargetSide(EnumValue):
    """The side of a value to be on."""

    AT_MOST = "at-most"
    AT_LEAST = "at-least"

    def is_met(self, value: float, wanted: float) -> bool:
        """Whether a value is on this side of the one wanted."""
        return (
            value <= wanted if self is InitiativeTargetSide.AT_MOST else value >= wanted
        )

    def better_of(self, one: float, other: float) -> float:
        """The one further along on this side."""
        return one if self.is_met(one, other) else other
