"""The path of a page of one of our own sites."""

from functools import total_ordering

from jupiter.framework.errors import InputValidationError
from jupiter.framework.primitive import Primitive
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, value


@value
@total_ordering
class UrlPath(AtomicValue[str]):
    """The path of a page, which is what comes after the address of its site."""

    the_path: str

    def __lt__(self, other: object) -> bool:
        """Compare this with another."""
        if not isinstance(other, UrlPath):
            raise Exception(f"Cannot compare a UrlPath with {other.__class__.__name__}")
        return self.the_path < other.the_path

    def __str__(self) -> str:
        """Transform this to a string version."""
        return self.the_path


class UrlPathDatabaseEncoder(PrimitiveAtomicValueDatabaseEncoder[UrlPath]):
    """Encode to a database primitive."""

    def to_primitive(self, value: UrlPath) -> Primitive:
        """Encode to a database primitive."""
        return value.the_path


class UrlPathDatabaseDecoder(PrimitiveAtomicValueDatabaseDecoder[UrlPath]):
    """Decode from a database primitive."""

    def from_raw_str(self, value: str) -> UrlPath:
        """Decode from a raw string."""
        path_str: str = value.strip()

        # It starts at the root of a site, and is not the address of another one.
        if (
            not path_str.startswith("/")
            or path_str.startswith("//")
            or any(char.isspace() for char in path_str)
        ):
            raise InputValidationError(f"Invalid URL path '{value}'")
        return UrlPath(path_str)
