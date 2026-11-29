"""A note an admin leaves on an invite, for themselves and the other admins."""

from jupiter.framework.errors import InputValidationError
from jupiter.framework.primitive import Primitive
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value

_MAX_LENGTH = 500


@hashable_value
class InviteNote(AtomicValue[str]):
    """A note an admin leaves on an invite, such as who it is for and why."""

    the_note: str

    def _validate(self) -> None:
        if len(self.the_note) == 0:
            raise InputValidationError("An invite note cannot be empty")
        if len(self.the_note) > _MAX_LENGTH:
            raise InputValidationError(
                f"An invite note can have at most {_MAX_LENGTH} characters"
            )

    def __str__(self) -> str:
        """The string representation."""
        return self.the_note


class InviteNoteDatabaseEncoder(PrimitiveAtomicValueDatabaseEncoder[InviteNote]):
    """Encode to a database primitive."""

    def to_primitive(self, value: InviteNote) -> Primitive:
        """Encode to a database primitive."""
        return value.the_note


class InviteNoteDatabaseDecoder(PrimitiveAtomicValueDatabaseDecoder[InviteNote]):
    """Decode from a database primitive."""

    def from_raw_str(self, primitive: str) -> InviteNote:
        """Decode from a raw string."""
        return InviteNote(primitive.strip())
