"""The public keys licenses are verified against, by key id."""

from collections.abc import Mapping
from typing import Final

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import load_pem_public_key
from jupiter.core.env import Env
from jupiter.core.licensing.kid import LicenseKid

# The keys real licenses are signed with. Rotating means adding the new one in a
# release before the signer switches to it, and never removing an old one, since
# old files must keep verifying (ADR 0024).
#
# TODO(owner): put the production public key here, as `LicenseKid(...)` and PEM.
_PROD_PUBLIC_KEYS_PEM: Final[Mapping[LicenseKid, str]] = {}


def _load(pem: str) -> Ed25519PublicKey:
    key = load_pem_public_key(pem.encode("utf-8"))
    if not isinstance(key, Ed25519PublicKey):
        raise Exception("A license verification key has to be an Ed25519 key")
    return key


def trusted_public_keys(
    env: Env, signing_kid: LicenseKid | None, signing_public_key_pem: str | None
) -> Mapping[LicenseKid, Ed25519PublicKey]:
    """The keys a deployment in this environment trusts, by key id.

    Production trusts the production keys only, whatever it is given. Anywhere
    else a deployment also trusts the public half of the key it signs with, if it
    has one: that is what lets a developer's machine, or a staging deployment,
    accept the licenses it signs itself.
    """
    keys = {kid: _load(pem) for kid, pem in _PROD_PUBLIC_KEYS_PEM.items()}
    if (
        env != Env.PRODUCTION
        and signing_kid is not None
        and signing_public_key_pem is not None
    ):
        keys[signing_kid] = _load(signing_public_key_pem)
    return keys
