"""What an iPhone or an iPad gives us to push to it."""

import re
from typing import Final

from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.realm import only_in_realm
from jupiter.framework.value import SecretValue, secret_value

# Apple says not to count on the length. It is 32 bytes today, and at most 100.
_TOKEN_RE: Final[re.Pattern[str]] = re.compile(r"(?:[0-9a-f]{2}){16,100}")


@secret_value
@only_in_realm()
class AppleDeviceToken(SecretValue):
    """What an iPhone or an iPad gives us to push to it, checked.

    It is only ever stored or sent as the target of a `PushAddress`.
    """

    the_token: str

    @staticmethod
    def from_raw(raw: str) -> "AppleDeviceToken":
        """Read one, always the same way, so that two of the same one are equal.

        It ends up in the address that is called, so it can be nothing but what it should.
        """
        token = raw.lower()
        if _TOKEN_RE.fullmatch(token) is None:
            raise InputValidationError("This is not the token of an Apple device")
        return AppleDeviceToken(token)
