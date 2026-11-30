"""The public keys real licenses are verified against, by key id."""

from collections.abc import Mapping
from typing import Final

from jupiter.core.licensing.kid import LicenseKid
from jupiter.core.licensing.public_key import LicensePublicKey

# The keys real licenses are signed with. Rotating means adding the new one in a
# release before the signer switches to it, and never removing an old one, since
# old files must keep verifying (ADR 0024). Which of these a deployment trusts,
# and what else, is `JupiterGlobalProperties.trusted_public_keys`.
#
# TODO(owner): put the production public key here, as `LicenseKid(...)` and
# `LicensePublicKey(...)`.
PROD_PUBLIC_KEYS: Final[Mapping[LicenseKid, LicensePublicKey]] = {}
