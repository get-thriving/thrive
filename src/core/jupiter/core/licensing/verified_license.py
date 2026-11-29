"""A license whose signature checked out."""

from jupiter.core.licensing.license_claims import LicenseClaims
from jupiter.core.licensing.license_kid import LicenseKid
from jupiter.core.licensing.license_token_text import LicenseTokenText
from jupiter.framework.realm.realm import DatabaseRealm, only_in_realm
from jupiter.framework.value import CompositeValue, value


@value
@only_in_realm(DatabaseRealm)
class VerifiedLicense(CompositeValue):
    """A license whose signature checked out, with what it says."""

    token: LicenseTokenText
    kid: LicenseKid
    claims: LicenseClaims
