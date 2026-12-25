"""A Slack channel name."""

import re
from typing import Final

from jupiter.framework.errors import InputValidationError
from jupiter.framework.primitive import Primitive
from jupiter.framework.realm.standard import (
    PrimitiveAtomicValueDatabaseDecoder,
    PrimitiveAtomicValueDatabaseEncoder,
)
from jupiter.framework.value import AtomicValue, hashable_value

_SLACK_CHANNEL_NAME_RE: Final[re.Pattern[str]] = re.compile(r"^[a-z0-9._-]+$")


@hashable_value
class SlackChannelName(AtomicValue[str]):
    """A Slack channel name."""

    the_name: str

    def _validate(self) -> None:
        """Validate the channel name."""
        if len(self.the_name) == 0:
            raise InputValidationError("Expected Slack channel name to be non-empty")
        if not _SLACK_CHANNEL_NAME_RE.match(self.the_name):
            raise InputValidationError(
                f"Expected Slack channel name '{self.the_name}' to match '{_SLACK_CHANNEL_NAME_RE.pattern}'",
            )

    def __str__(self) -> str:
        """Transform this to a string version."""
        return self.the_name


class SlackChannelNameDatabaseEncoder(
    PrimitiveAtomicValueDatabaseEncoder[SlackChannelName]
):
    """Encode to a database primitive."""

    def to_primitive(self, value: SlackChannelName) -> Primitive:
        """Encode to a primitive."""
        return value.the_name


class SlackChannelNameDatabaseDecoder(
    PrimitiveAtomicValueDatabaseDecoder[SlackChannelName]
):
    """Decode from a database primitive."""

    def from_raw_str(self, value: str) -> SlackChannelName:
        """Decode from a raw string."""
        return SlackChannelName(value.strip())
