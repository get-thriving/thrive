"""The id an invite goes by outside of the database: the one in its link."""

import uuid

from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value


@hashable_value
class InviteExternalId(AtomicValue[str]):
    """A random GUID, which is what makes the link of an invite hard to guess."""

    the_id: str

    def _validate(self) -> None:
        try:
            uuid.UUID(self.the_id, version=4)
        except (ValueError, TypeError) as err:
            raise InputValidationError("Invite id must be a valid UUID v4") from err

    @staticmethod
    def new_external_id() -> "InviteExternalId":
        """Construct a new external id."""
        return InviteExternalId(str(uuid.uuid4()))

    def __str__(self) -> str:
        """The string representation."""
        return self.the_id


class InviteExternalIdDatabaseEncoder(
    PrimitiveAtomicValueDatabaseEncoder[InviteExternalId]
):
    """Encode to a database primitive."""

    def to_primitive(self, value: InviteExternalId) -> str:
        """Encode to a database primitive."""
        return value.the_id


class InviteExternalIdDatabaseDecoder(
    PrimitiveAtomicValueDatabaseDecoder[InviteExternalId]
):
    """Decode from a database primitive."""

    def from_raw_str(self, primitive: str) -> InviteExternalId:
        """Decode from a raw string."""
        return InviteExternalId(primitive.strip())
