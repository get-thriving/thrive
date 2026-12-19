"""How a book is listed in the catalogue."""

from typing import Literal

from jupiter.framework.testing.sample.genre import Genre
from jupiter.framework.value import CompositeValue, value


@value
class CatalogueEntry(CompositeValue):
    """A listing, with a field of each shape a composite value can have."""

    wing: Literal["east", "west"]
    keywords: list[str]
    copies_by_branch: dict[str, int]
    genres: set[Genre]
    note: str | None
    see_also: list["CatalogueEntry"]
