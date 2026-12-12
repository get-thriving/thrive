"""Make this machine's key for signing development licenses (ADR 0024).

Writes `secrets/license-dev-private.pem`, which is not committed. It does nothing
if the file is already there, so running it again never changes the key a machine
signs with. Run from the root of the repository, by `mise run install`.

`tasks/_common.sh` hands the key to the services it starts as
`LICENSE_SIGNING_PRIVATE_KEY`, with `dev-1` as `LICENSE_SIGNING_KID`.
"""

import os
from pathlib import Path

from jupiter.core.licensing.private_key import LicensePrivateKey

SECRETS = Path("secrets")
PRIVATE = SECRETS / "license-dev-private.pem"


def main() -> None:
    """Generate the key, unless it is there."""
    if PRIVATE.exists():
        return
    SECRETS.mkdir(exist_ok=True)
    PRIVATE.write_text(LicensePrivateKey.generate().the_pem, encoding="utf-8")
    os.chmod(PRIVATE, 0o600)


if __name__ == "__main__":
    main()
