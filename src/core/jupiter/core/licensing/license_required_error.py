"""The error for doing something that needs a license in force, without one."""

from jupiter.framework.errors import InputValidationError


class LicenseRequiredError(InputValidationError):
    """Raised when a license in force is needed and there is none.

    It is a kind of input validation error on purpose: it is a refusal, not a
    failure, so it is not recorded as one, and every surface that shows the
    message of a refusal to the person shows this one too. The WebAPI answers it
    with a 402 of its own.
    """
