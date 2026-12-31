"""A generic entity id."""

from functools import total_ordering

from jupiter.framework.realm.realm import (
    DatabaseRealm,
    RealmDecoder,
    RealmDecodingError,
    RealmEncoder,
    RealmThing,
    WebRealm,
)
from jupiter.framework.value import AtomicValue, hashable_value


@hashable_value
@total_ordering
class EntityId(AtomicValue[str]):
    """A generic entity id."""

    the_id: str

    def as_int(self) -> int:
        """Return an integer form of this, if possible."""
        if self.the_id == "bad-entity-id":
            return -1
        return int(self.the_id)

    def __lt__(self, other: object) -> bool:
        """Compare this with another."""
        if not isinstance(other, EntityId):
            raise Exception(
                f"Cannot compare an entity id with {other.__class__.__name__}",
            )
        # Ids are numbers kept as strings, and "10" must come after "9".
        if self.the_id.isdecimal() and other.the_id.isdecimal():
            return int(self.the_id) < int(other.the_id)
        return self.the_id < other.the_id

    def __str__(self) -> str:
        """Transform this to a string version."""
        return self.the_id


class EntityIdDatabaseEncoder(RealmEncoder[EntityId, DatabaseRealm]):
    """Entity id encoder for the database realm."""

    def encode(self, value: EntityId) -> RealmThing:
        """Encode to a database realm."""
        return value.as_int()


class EntityIdWebEncoder(RealmEncoder[EntityId, WebRealm]):
    """Entity id encoder for the database realm."""

    def encode(self, value: EntityId) -> RealmThing:
        """Encode to a database realm."""
        return value.the_id


class EntityIdDatabaseDecoder(RealmDecoder[EntityId, DatabaseRealm]):
    """Entity id decoder for the database realm."""

    def decode(self, value: RealmThing) -> EntityId:
        """Decode from a database realm."""
        if not isinstance(value, (int, str)):
            raise RealmDecodingError(
                f"Expected value for {self.__class__} to be an int or string but was {value}"
            )

        return EntityId(str(value))


BAD_REF_ID = EntityId("bad-entity-id")
