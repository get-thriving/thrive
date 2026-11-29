"""A license whose signature checked out."""

from dataclasses import dataclass

from jupiter.core.licensing.license_claims import LicenseClaims
from jupiter.core.licensing.license_kid import LicenseKid
from jupiter.core.licensing.license_token_text import LicenseTokenText


@dataclass(frozen=True)
class VerifiedLicense:
    """A license whose signature checked out, with what it says."""

    token: LicenseTokenText
    kid: LicenseKid
    claims: LicenseClaims
