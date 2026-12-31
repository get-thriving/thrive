"""A license as the file a buyer keeps and uploads."""

from typing import Final

from jupiter.core.commerce.sub.issued_license.root import IssuedLicense
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.token_text import LicenseTokenText
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.value import CompositeValue, value

# What the name of a license file ends with, which an admin picks on the license
# page of their instance.
LICENSE_FILE_EXTENSION: Final[str] = ".thrive-license"


@value
class LicenseFile(CompositeValue):
    """A `.thrive-license` file: the signed token as text, and what to call it.

    It is what the store hands over on the success page, and what the license
    emails attach. The name carries the day the license runs to, so that the files
    of successive renewals don't overwrite one another.
    """

    file_name: str
    text: LicenseTokenText
    licensee_name: LicenseeName | None
    # When the period it was paid for ends. Its grace comes after it.
    ends_at: Timestamp

    @staticmethod
    def from_issued_license(
        issued_license: IssuedLicense, licensee_name: LicenseeName | None
    ) -> "LicenseFile":
        """The file of a license commerce issued."""
        return LicenseFile(
            file_name=f"thrive-{issued_license.ends_at.as_date()}{LICENSE_FILE_EXTENSION}",
            text=issued_license.token,
            licensee_name=licensee_name,
            ends_at=issued_license.ends_at,
        )
