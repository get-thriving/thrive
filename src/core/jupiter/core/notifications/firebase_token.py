"""What an Android phone or tablet gives us to push to it."""

import re
from typing import Final

from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import only_in_realm
from jupiter.framework.value import SecretValue, secret_value

# Google documents neither the characters nor the length: these are of what it gives,
# with room to spare.
_TOKEN_RE: Final[re.Pattern[str]] = re.compile(r"[A-Za-z0-9_:.-]{32,2048}")


@secret_value
@only_in_realm()
class FirebaseToken(SecretValue):
    """What an Android phone or tablet gives us to push to it, checked.

    It is only ever stored or sent as the target of a `PushAddress`.
    """

    the_token: str

    @staticmethod
    def from_raw(raw: str) -> "FirebaseToken":
        """Read one, and check it as far as one can without asking Google."""
        if _TOKEN_RE.fullmatch(raw) is None:
            raise InputValidationError("This is not the token of an Android device")
        return FirebaseToken(raw)
