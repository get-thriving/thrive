"""The public keys licenses are verified against, by key id."""

from collections.abc import Mapping
from typing import Final

from jupiter.core.env import Env
from jupiter.core.licensing.kid import LicenseKid
from jupiter.core.licensing.public_key import LicensePublicKey
from jupiter.core.licensing.signing_key import LicenseSigningKey

# The keys real licenses are signed with. Rotating means adding the new one in a
# release before the signer switches to it, and never removing an old one, since
# old files must keep verifying (ADR 0024).
#
# TODO(owner): put the production public key here, as `LicenseKid(...)` and
# `LicensePublicKey(...)`.
_PROD_PUBLIC_KEYS: Final[Mapping[LicenseKid, LicensePublicKey]] = {}


def trusted_public_keys(
    env: Env, signing_key: LicenseSigningKey | None
) -> Mapping[LicenseKid, LicensePublicKey]:
    """The keys a deployment in this environment trusts, by key id.

    Production trusts the production keys only, whatever it is given. Anywhere
    else a deployment also trusts the public half of the key it signs with, if it
    has one: that is what lets a developer's machine, or a staging deployment,
    accept the licenses it signs itself.
    """
    keys = dict(_PROD_PUBLIC_KEYS)
    if env != Env.PRODUCTION and signing_key is not None:
        keys[signing_key.kid] = signing_key.private_key.public_key()
    return keys
