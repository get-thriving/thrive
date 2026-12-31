"""The size of a book."""

from jupiter.framework.errors import InputValidationError
from jupiter.framework.value import CompositeValue, value


@value
class Dimensions(CompositeValue):
    """How wide and tall a book is, in millimetres."""

    width_mm: int
    height_mm: int

    def _validate(self) -> None:
        if self.width_mm <= 0 or self.height_mm <= 0:
            raise InputValidationError("A book has a size")
