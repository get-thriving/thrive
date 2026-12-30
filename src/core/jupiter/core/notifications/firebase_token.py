"""What an Android phone or tablet gives us to push to it."""

import re
from typing import Final

from jupiter.framework.errors import InputValidationError

# Google documents neither the characters nor the length: these are of what it gives,
# with room to spare.
_TOKEN_RE: Final[re.Pattern[str]] = re.compile(r"[A-Za-z0-9_:.-]{32,2048}")


def checked_firebase_token(raw: str) -> str:
    """Check a registration token, as far as one can without asking Google."""
    if _TOKEN_RE.fullmatch(raw) is None:
        raise InputValidationError("This is not the token of an Android device")
    return raw
