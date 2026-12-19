"""The genre of a book."""

from jupiter.framework.value import EnumValue, enum_value


@enum_value
class Genre(EnumValue):
    """The genre of a book."""

    FICTION = "fiction"
    HISTORY = "history"
    SCIENCE = "science"
