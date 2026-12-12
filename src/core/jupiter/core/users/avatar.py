"""A user avatar image."""

import base64
import hashlib
from html import escape
from typing import Final

from jupiter.core.users.name import UserName
from jupiter.framework.errors import InputValidationError
from jupiter.framework.primitive import Primitive
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value

_SVG_DATA_URL_PREFIX: Final = "data:image/svg+xml;base64,"

# Each one is dark enough for white initials to be read on it.
_BACKGROUNDS: Final = (
    "#b3362c",
    "#a8551b",
    "#7a6a12",
    "#3f7a2a",
    "#17775f",
    "#1b6f93",
    "#2f5bb7",
    "#5a47b0",
    "#8a3d9c",
    "#a8326a",
    "#5d6b78",
    "#7a5340",
)


@hashable_value
class Avatar(AtomicValue[str]):
    """A user avatar image."""

    avatar_as_data_url: str

    @staticmethod
    def from_user_name(user_name: UserName) -> "Avatar":
        """A square with the person's initials, in a colour that follows the name."""
        name = user_name.the_name
        words = name.split()
        ends = [words[0], words[-1]] if len(words) > 1 else words
        initials = "".join(word[0] for word in ends).upper()
        digest = hashlib.sha256(name.encode("utf-8")).digest()
        background = _BACKGROUNDS[digest[0] % len(_BACKGROUNDS)]
        svg = (
            '<svg xmlns="http://www.w3.org/2000/svg" width="200" height="200">'
            f'<rect width="200" height="200" fill="{background}"/>'
            '<text x="100" y="100" dy="0.35em" text-anchor="middle" fill="#ffffff" '
            'font-family="Helvetica Neue,Helvetica,Arial,sans-serif" font-size="80">'
            f"{escape(initials)}</text></svg>"
        )
        encoded = base64.b64encode(svg.encode("utf-8")).decode("ascii")
        return Avatar(_SVG_DATA_URL_PREFIX + encoded)


class AvatarDatabaseEncoder(PrimitiveAtomicValueDatabaseEncoder[Avatar]):
    """Encode to a database primitive."""

    def to_primitive(self, value: Avatar) -> Primitive:
        """Encode to a database primitive."""
        return value.avatar_as_data_url


class AvatarDatabaseDecoder(PrimitiveAtomicValueDatabaseDecoder[Avatar]):
    """Decode from a database primitive."""

    def from_raw_str(self, primitive: str) -> Avatar:
        """Decode from a raw string."""
        if not primitive.startswith(_SVG_DATA_URL_PREFIX):
            raise InputValidationError("Seems like the avatar doesn't look right")

        return Avatar(primitive)
