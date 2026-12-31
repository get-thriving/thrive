"""The ISBN of a book."""

import re
from typing import Final

from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import (
    DatabaseRealm,
    RealmDecoder,
    RealmDecodingError,
    RealmEncoder,
    RealmThing,
)
from jupiter.framework.value import AtomicValue, hashable_value

_ISBN_RE: Final[re.Pattern[str]] = re.compile(r"^\d{13}$")


@hashable_value
class Isbn(AtomicValue[str]):
    """An ISBN-13, as thirteen digits."""

    the_isbn: str

    def _validate(self) -> None:
        if not _ISBN_RE.match(self.the_isbn):
            raise InputValidationError(f"Not an ISBN: {self.the_isbn!r}")


class IsbnDatabaseEncoder(RealmEncoder[Isbn, DatabaseRealm]):
    """Encode an ISBN for the database."""

    def encode(self, value: Isbn) -> RealmThing:
        """Encode an ISBN for the database."""
        return value.the_isbn


class IsbnDatabaseDecoder(RealmDecoder[Isbn, DatabaseRealm]):
    """Decode an ISBN from the database."""

    def decode(self, value: RealmThing) -> Isbn:
        """Decode an ISBN from the database."""
        if not isinstance(value, str):
            raise RealmDecodingError(f"Expected an ISBN string but got {value!r}")
        try:
            return Isbn(value)
        except InputValidationError as err:
            raise RealmDecodingError(str(err)) from err
