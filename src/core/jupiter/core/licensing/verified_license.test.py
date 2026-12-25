"""Tests for verifying a license: its signature, its key and what it says."""

import base64
import json
from typing import Any, cast

import jwt
import pytest
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.claims import LicenseClaims
from jupiter.core.licensing.grace_days import LicenseGraceDays
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.invalid_license_token_error import InvalidLicenseTokenError
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.kid import LicenseKid
from jupiter.core.licensing.private_key import LicensePrivateKey
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.signing_key import LicenseSigningKey
from jupiter.core.licensing.testing.builders import (
    DEV_LICENSE_KID,
    DEV_SIGNING_KEY,
    dev_token,
    hosted_claims,
    instance_claims,
    verify_license,
)
from jupiter.core.licensing.token_text import LicenseTokenText
from jupiter.core.licensing.verified_license import VerifiedLicense
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.errors import InputValidationError


def _segment(raw: dict[str, Any]) -> str:
    return base64.urlsafe_b64encode(json.dumps(raw).encode()).rstrip(b"=").decode()


def _unsegment(segment: str) -> dict[str, Any]:
    return cast(
        dict[str, Any],
        json.loads(base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4))),
    )


@pytest.mark.parametrize("claims", [instance_claims(), hosted_claims()])
def test_a_signed_license_verifies_and_says_what_it_was_signed_with(
    claims: LicenseClaims,
) -> None:
    """Signing then verifying gives back the same claims and the key id."""
    token = dev_token(claims)

    verified = verify_license(token)

    assert verified.claims == claims
    assert verified.kid == DEV_LICENSE_KID
    assert verified.token == token


def test_a_tampered_token_is_refused() -> None:
    """Changing what a license says, with the signature left alone, fails."""
    header, payload, signature = str(dev_token(instance_claims())).split(".")
    changed = _unsegment(payload)
    changed["seats"] = 5000
    forged = LicenseTokenText(".".join([header, _segment(changed), signature]))

    with pytest.raises(InvalidLicenseTokenError, match="signature"):
        verify_license(forged)


def test_a_license_signed_by_somebody_else_is_refused() -> None:
    """A key we know by id but with another private half does not verify."""
    other = LicenseSigningKey(
        kid=DEV_LICENSE_KID, private_key=LicensePrivateKey.generate()
    )
    forged = LicenseTokenText.from_claims(instance_claims(), other)

    with pytest.raises(InvalidLicenseTokenError, match="signature"):
        verify_license(forged)


def test_an_unknown_key_id_is_refused() -> None:
    """A license signed with a key that is not in the registry is refused."""
    other = LicenseSigningKey(
        kid=LicenseKid("not-known-1"), private_key=LicensePrivateKey.generate()
    )
    token = LicenseTokenText.from_claims(instance_claims(), other)

    with pytest.raises(InvalidLicenseTokenError, match="does not trust"):
        verify_license(token)


def test_verifying_trusts_exactly_the_keys_it_is_given() -> None:
    """With a production-like key, its licenses verify and the dev ones do not."""
    prod = LicenseSigningKey(
        kid=LicenseKid("prod-test-1"), private_key=LicensePrivateKey.generate()
    )
    prod_kid = prod.kid
    trusted = {prod_kid: prod.private_key.public_key()}

    good = LicenseTokenText.from_claims(hosted_claims(), prod)
    dev = dev_token(hosted_claims())

    assert VerifiedLicense.from_license_text(good, trusted).kid == prod_kid
    with pytest.raises(InvalidLicenseTokenError):
        VerifiedLicense.from_license_text(dev, trusted)


def test_text_that_is_not_a_license_is_refused() -> None:
    """Something that is not even shaped like a token is not a license."""
    with pytest.raises(InputValidationError, match="not a license"):
        LicenseTokenText("hello there")
    with pytest.raises(InvalidLicenseTokenError, match="not a license"):
        verify_license(LicenseTokenText("a.b.c"))


def test_a_token_that_says_another_algorithm_is_refused() -> None:
    """The algorithm comes from us, not from the token: no HS256 or none."""
    forged = LicenseTokenText(
        jwt.encode(
            {"jti": "x", "iss": "get-thriving.com"},
            "secret-secret-secret-secret-secret-secret",
            algorithm="HS256",
            headers={"kid": str(DEV_LICENSE_KID)},
        )
    )

    with pytest.raises(InvalidLicenseTokenError, match="not signed in a way"):
        verify_license(forged)


def test_a_license_from_another_issuer_is_refused() -> None:
    """Right key, but not ours to have signed."""
    forged = LicenseTokenText(
        jwt.encode(
            {"jti": "x", "iss": "evil.example.com"},
            DEV_SIGNING_KEY.private_key.the_pem,
            algorithm="EdDSA",
            headers={"kid": str(DEV_LICENSE_KID)},
        )
    )

    with pytest.raises(InvalidLicenseTokenError):
        verify_license(forged)


def test_a_signed_token_that_is_missing_something_is_refused() -> None:
    """Validly signed, but no seats or dates: it makes no sense."""
    incomplete = LicenseTokenText(
        jwt.encode(
            {"jti": "x", "iss": "get-thriving.com", "channel": "self-hosted"},
            DEV_SIGNING_KEY.private_key.the_pem,
            algorithm="EdDSA",
            headers={"kid": str(DEV_LICENSE_KID)},
        )
    )

    with pytest.raises(InvalidLicenseTokenError, match="missing something"):
        verify_license(incomplete)


def test_an_expired_license_still_verifies() -> None:
    """Validity is the access service's business, so that expired ones can be shown."""
    claims = LicenseClaims(
        jti=LicenseJti.new_jti(),
        channel=LicenseChannel.SELF_HOSTED,
        holder_kind=LicenseHolderKind.INSTANCE,
        holder_user_ref_id=None,
        seats=LicenseSeats(1),
        starts_at=Timestamp.from_unix_timestamp(1_000_000_000),
        ends_at=Timestamp.from_unix_timestamp(1_100_000_000),
        grace_days=LicenseGraceDays(0),
        licensee_name=None,
        licensee_email=None,
    )

    verified = verify_license(dev_token(claims))

    assert verified.claims == claims


def test_a_token_whose_key_id_is_not_one_is_refused() -> None:
    """It cannot say which key signed it."""
    header = base64.urlsafe_b64encode(
        json.dumps({"alg": "EdDSA", "kid": "not a key id!"}).encode()
    ).decode()
    forged = LicenseTokenText(f"{header.rstrip('=')}.e30.c2ln")

    with pytest.raises(InvalidLicenseTokenError, match="which key signed it"):
        verify_license(forged)
