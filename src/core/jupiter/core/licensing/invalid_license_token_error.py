"""The error raised when a license can't be trusted."""

from jupiter.framework.errors import InputValidationError


class InvalidLicenseTokenError(InputValidationError):
    """A license that is malformed, signed with a key we don't trust, or forged.

    The message says why in words a person can act on, and says nothing that
    helps forge one.
    """
