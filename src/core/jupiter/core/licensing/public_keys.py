"""The public keys licenses are verified against, by key id."""

from collections.abc import Mapping
from typing import Final

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey
from cryptography.hazmat.primitives.serialization import load_pem_public_key
from jupiter.core.env import Env
from jupiter.core.licensing.dev_signing_key import DEV_LICENSE_KID
from jupiter.core.licensing.license_kid import LicenseKid

# The public half of `dev_signing_key.py`.
_DEV_PUBLIC_KEY_PEM: Final[
    str
] = """\
-----BEGIN PUBLIC KEY-----
MCowBQYDK2VwAyEAJ11uFxzhyKl2u3x/xe/7gcPQescGkp7iH70lgYIQuAE=
-----END PUBLIC KEY-----
"""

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


def trusted_public_keys(env: Env) -> Mapping[LicenseKid, Ed25519PublicKey]:
    """The keys a deployment in this environment trusts, by key id.

    Production trusts the production keys only. Staging and development trust
    those and the development key as well.
    """
    keys = {kid: _load(pem) for kid, pem in _PROD_PUBLIC_KEYS_PEM.items()}
    if env != Env.PRODUCTION:
        keys[DEV_LICENSE_KID] = _load(_DEV_PUBLIC_KEY_PEM)
    return keys
