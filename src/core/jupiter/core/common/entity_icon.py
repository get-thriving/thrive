"""The icon for an entity."""

from typing import cast

import emoji
from jupiter.framework.errors import InputValidationError
from jupiter.framework.primitive import Primitive
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value


@hashable_value
class EntityIcon(AtomicValue[str]):
    """The icon for an entity."""

    the_icon: str

    def _validate(self) -> None:
        """Validate that this is one emoji."""
        if not emoji.is_emoji(self.the_icon):
            raise InputValidationError(f"Expected an icon, but got {self.the_icon!r}")

    def __str__(self) -> str:
        """Transform this to a string version."""
        return self.the_icon


class EntityIconDatabaseEncoder(PrimitiveAtomicValueDatabaseEncoder[EntityIcon]):
    """Encode to a database primitive."""

    def to_primitive(self, value: EntityIcon) -> Primitive:
        """Encode to a database primitive."""
        return value.the_icon


class EntityIconDatabaseDecoder(PrimitiveAtomicValueDatabaseDecoder[EntityIcon]):
    """Decode from a database primitive."""

    def from_raw_str(self, value: str) -> EntityIcon:
        """Decode from a raw string."""
        entity_icon = value.strip()

        if not emoji.is_emoji(entity_icon):
            # An emoji can be given by its name, as in `:rocket:`.
            entity_icon = cast(str, emoji.emojize(entity_icon)).strip()

        return EntityIcon(entity_icon)
