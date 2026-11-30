"""The key a deployment signs licenses with, and what it is called."""

from jupiter.core.licensing.kid import LicenseKid
from jupiter.core.licensing.private_key import LicensePrivateKey
from jupiter.framework.realm.realm import DatabaseRealm, only_in_realm
from jupiter.framework.value import CompositeValue, value


@value
@only_in_realm(DatabaseRealm)
class LicenseSigningKey(CompositeValue):
    """A private key and its id, which goes in the header of what it signs."""

    kid: LicenseKid
    private_key: LicensePrivateKey
