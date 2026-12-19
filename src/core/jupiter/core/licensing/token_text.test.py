"""Tests for the text of a signed license."""

import jwt
import pytest
from jupiter.core.licensing.testing.builders import (
    DEV_LICENSE_KID,
    DEV_SIGNING_KEY,
    instance_claims,
)
from jupiter.core.licensing.token_text import (
    LICENSE_ISSUER,
    LICENSE_TOKEN_ALGORITHM,
    LicenseTokenText,
)
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_a_token_is_signed_from_claims() -> None:
    """With the key's id in the header, and us as its issuer."""
    claims = instance_claims()
    token = LicenseTokenText.from_claims(claims, DEV_SIGNING_KEY)

    header = jwt.get_unverified_header(str(token))
    payload = jwt.decode(
        str(token),
        str(DEV_SIGNING_KEY.private_key.public_key()),
        algorithms=[LICENSE_TOKEN_ALGORITHM],
        options={"verify_exp": False, "verify_nbf": False, "verify_iat": False},
    )
    assert header["alg"] == "EdDSA"
    assert header["kid"] == str(DEV_LICENSE_KID)
    assert payload["iss"] == LICENSE_ISSUER == "get-thriving.com"
    assert payload == {**claims.to_token_payload(), "iss": LICENSE_ISSUER}


def test_a_token_is_stored_and_read_back() -> None:
    """As its text, without spaces around it."""
    token = LicenseTokenText.from_claims(instance_claims(), DEV_SIGNING_KEY)

    assert stored(token) == str(token)
    assert stored_and_read_back(token) == token
    assert read(LicenseTokenText, f"\n{token}\n") == token


@pytest.mark.parametrize(
    "raw", ["", "a.b", "a.b.c.d", "a.b c.d", "a.b.c\n", "a." + "x" * 8000 + ".c"]
)
def test_what_is_not_a_compact_jwt_is_refused(raw: str) -> None:
    """Three parts, no spaces, not empty and not too long."""
    with pytest.raises(InputValidationError, match="not a license"):
        LicenseTokenText(raw)
