"""Private keys in PEM, as they come out of environment variables."""

import re
from typing import Final

_PEM_BODY_RE: Final[re.Pattern[str]] = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----(.*?)-----END [A-Z ]*PRIVATE KEY-----", re.S
)


def normalized_private_key_pem(raw: str) -> str:
    r"""Rebuild a well-formed PKCS8 PEM from whatever an env var mangled it into.

    Handles surrounding quotes, literal ``\n`` sequences, CRLFs, newlines
    collapsed into spaces, and a missing BEGIN/END header.
    """
    pem = raw.strip().strip("'\"").replace("\\n", "\n").replace("\r", "")
    match = _PEM_BODY_RE.search(pem)
    body = match.group(1) if match else pem
    body = re.sub(r"\s+", "", body)
    lines = [body[i : i + 64] for i in range(0, len(body), 64)]
    return "\n".join(
        ["-----BEGIN PRIVATE KEY-----", *lines, "-----END PRIVATE KEY-----", ""]
    )
