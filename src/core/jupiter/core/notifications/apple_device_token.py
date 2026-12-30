"""What an iPhone or an iPad gives us to push to it."""

import re
from typing import Final

from jupiter.framework.errors import InputValidationError

# Apple says not to count on the length. It is 32 bytes today, and at most 100.
_TOKEN_RE: Final[re.Pattern[str]] = re.compile(r"(?:[0-9a-f]{2}){16,100}")


def checked_apple_device_token(raw: str) -> str:
    """Check a device token, and write it always the same way.

    It ends up in the address that is called, so it can be nothing but what it should.
    """
    token = raw.lower()
    if _TOKEN_RE.fullmatch(token) is None:
        raise InputValidationError("This is not the token of an Apple device")
    return token
