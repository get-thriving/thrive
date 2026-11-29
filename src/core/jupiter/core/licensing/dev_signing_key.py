"""The key that signs licenses in development.

Its private half is committed on purpose. It signs development and staging
licenses only: a production build trusts none of the development keys (see
`public_keys.py`), so a license signed with it is worth nothing in production.
The key that signs real licenses lives in the hosted deployment's config and
nowhere else (ADR 0024).
"""

from typing import Final

from jupiter.core.licensing.license_kid import LicenseKid

DEV_LICENSE_KID: Final[LicenseKid] = LicenseKid("dev-1")

DEV_LICENSE_SIGNING_KEY_PEM: Final[
    str
] = """\
-----BEGIN PRIVATE KEY-----
MC4CAQAwBQYDK2VwBCIEIFtLa3A+lRgLNWdBaNq5DDuZKxt4WsEXR1eullSWJEUM
-----END PRIVATE KEY-----
"""
