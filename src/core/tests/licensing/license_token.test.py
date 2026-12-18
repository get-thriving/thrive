"""Tests for signing and verifying licenses."""

import base64
import json
from typing import Any, cast

import jwt
import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.config import build_trusted_public_keys
from jupiter.core.env import Env
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.claims import LicenseClaims
from jupiter.core.licensing.grace_days import LicenseGraceDays
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.invalid_license_token_error import (
    InvalidLicenseTokenError,
)
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.kid import LicenseKid
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.private_key import LicensePrivateKey
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.signing_key import LicenseSigningKey
from jupiter.core.licensing.token_text import LicenseTokenText
from jupiter.core.licensing.verified_license import VerifiedLicense
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.errors import InputValidationError

_STARTS = Timestamp.from_unix_timestamp(1_800_000_000)
_ENDS = Timestamp.from_unix_timestamp(1_800_000_000 + 365 * 24 * 3600)


def _instance_claims() -> LicenseClaims:
    return LicenseClaims(
        jti=LicenseJti.new_jti(),
        channel=LicenseChannel.SELF_HOSTED,
        holder_kind=LicenseHolderKind.INSTANCE,
        holder_user_ref_id=None,
        seats=LicenseSeats(5),
        starts_at=_STARTS,
        ends_at=_ENDS,
        grace_days=LicenseGraceDays(30),
        licensee_name=LicenseeName("The Smiths"),
        licensee_email=EmailAddress("smith@example.com"),
    )


def _hosted_claims() -> LicenseClaims:
    return LicenseClaims(
        jti=LicenseJti.new_jti(),
        channel=LicenseChannel.HOSTED,
        holder_kind=LicenseHolderKind.USER,
        holder_user_ref_id=EntityId("42"),
        seats=LicenseSeats(1),
        starts_at=_STARTS,
        ends_at=_ENDS,
        grace_days=LicenseGraceDays(15),
        licensee_name=None,
        licensee_email=None,
    )


# What a developer's machine signs with, made up for the test.
DEV_LICENSE_KID = LicenseKid("dev-1")
_DEV_KEY = LicenseSigningKey(
    kid=DEV_LICENSE_KID, private_key=LicensePrivateKey.generate()
)


def _dev_token(claims: LicenseClaims) -> LicenseTokenText:
    return LicenseTokenText.from_claims(claims, _DEV_KEY)


def _verify(token: LicenseTokenText, env: Env = Env.LOCAL) -> VerifiedLicense:
    return VerifiedLicense.from_license_text(
        token, build_trusted_public_keys(env, _DEV_KEY)
    )


def _segment(raw: dict[str, Any]) -> str:
    return base64.urlsafe_b64encode(json.dumps(raw).encode()).rstrip(b"=").decode()


def _unsegment(segment: str) -> dict[str, Any]:
    return cast(
        dict[str, Any],
        json.loads(base64.urlsafe_b64decode(segment + "=" * (-len(segment) % 4))),
    )


@pytest.mark.parametrize("claims", [_instance_claims(), _hosted_claims()])
def test_a_signed_license_verifies_and_says_what_it_was_signed_with(
    claims: LicenseClaims,
) -> None:
    """Signing then verifying gives back the same claims and the key id."""
    token = _dev_token(claims)

    verified = _verify(token)

    assert verified.claims == claims
    assert verified.kid == DEV_LICENSE_KID
    assert verified.token == token


def test_the_signing_key_of_a_machine_is_trusted_outside_production() -> None:
    """What the machine signs with verifies against the public half of its key."""
    trusted = build_trusted_public_keys(Env.LOCAL, _DEV_KEY)

    assert DEV_LICENSE_KID in trusted
    token = _dev_token(_instance_claims())
    assert VerifiedLicense.from_license_text(token, trusted).kid == DEV_LICENSE_KID


def test_a_machine_without_a_signing_key_trusts_no_dev_license() -> None:
    """With no signing key configured, a license signed with one is not trusted."""
    token = _dev_token(_instance_claims())

    assert DEV_LICENSE_KID not in build_trusted_public_keys(Env.LOCAL, None)
    with pytest.raises(InvalidLicenseTokenError, match="does not trust"):
        VerifiedLicense.from_license_text(
            token, build_trusted_public_keys(Env.LOCAL, None)
        )


def test_a_tampered_token_is_refused() -> None:
    """Changing what a license says, with the signature left alone, fails."""
    header, payload, signature = str(_dev_token(_instance_claims())).split(".")
    changed = _unsegment(payload)
    changed["seats"] = 5000
    forged = LicenseTokenText(".".join([header, _segment(changed), signature]))

    with pytest.raises(InvalidLicenseTokenError, match="signature"):
        _verify(forged)


def test_a_license_signed_by_somebody_else_is_refused() -> None:
    """A key we know by id but with another private half does not verify."""
    other = LicenseSigningKey(
        kid=DEV_LICENSE_KID, private_key=LicensePrivateKey.generate()
    )
    forged = LicenseTokenText.from_claims(_instance_claims(), other)

    with pytest.raises(InvalidLicenseTokenError, match="signature"):
        _verify(forged)


def test_an_unknown_key_id_is_refused() -> None:
    """A license signed with a key that is not in the registry is refused."""
    other = LicenseSigningKey(
        kid=LicenseKid("not-known-1"), private_key=LicensePrivateKey.generate()
    )
    token = LicenseTokenText.from_claims(_instance_claims(), other)

    with pytest.raises(InvalidLicenseTokenError, match="does not trust"):
        _verify(token)


@pytest.mark.parametrize("env", [Env.LOCAL, Env.STAGING])
def test_development_and_staging_trust_the_dev_key(env: Env) -> None:
    """Dev licenses are good in the places that are not production."""
    token = _dev_token(_instance_claims())

    assert _verify(token, env).kid == DEV_LICENSE_KID


def test_a_dev_key_license_is_refused_by_a_production_build() -> None:
    """Production trusts none of the development keys, even when handed one."""
    token = _dev_token(_instance_claims())

    assert DEV_LICENSE_KID not in build_trusted_public_keys(Env.PRODUCTION, _DEV_KEY)
    with pytest.raises(InvalidLicenseTokenError, match="does not trust"):
        _verify(token, Env.PRODUCTION)


def test_verifying_trusts_exactly_the_keys_it_is_given() -> None:
    """With a production-like key, its licenses verify and the dev ones do not."""
    prod = LicenseSigningKey(
        kid=LicenseKid("prod-test-1"), private_key=LicensePrivateKey.generate()
    )
    prod_kid = prod.kid
    trusted = {prod_kid: prod.private_key.public_key()}

    good = LicenseTokenText.from_claims(_hosted_claims(), prod)
    dev = _dev_token(_hosted_claims())

    assert VerifiedLicense.from_license_text(good, trusted).kid == prod_kid
    with pytest.raises(InvalidLicenseTokenError):
        VerifiedLicense.from_license_text(dev, trusted)


def test_text_that_is_not_a_license_is_refused() -> None:
    """Something that is not even shaped like a token is not a license."""
    with pytest.raises(InputValidationError, match="not a license"):
        LicenseTokenText("hello there")
    with pytest.raises(InvalidLicenseTokenError, match="not a license"):
        _verify(LicenseTokenText("a.b.c"))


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
        _verify(forged)


def test_a_license_from_another_issuer_is_refused() -> None:
    """Right key, but not ours to have signed."""
    forged = LicenseTokenText(
        jwt.encode(
            {"jti": "x", "iss": "evil.example.com"},
            _DEV_KEY.private_key.the_pem,
            algorithm="EdDSA",
            headers={"kid": str(DEV_LICENSE_KID)},
        )
    )

    with pytest.raises(InvalidLicenseTokenError):
        _verify(forged)


def test_a_signed_token_that_is_missing_something_is_refused() -> None:
    """Validly signed, but no seats or dates: it makes no sense."""
    incomplete = LicenseTokenText(
        jwt.encode(
            {"jti": "x", "iss": "get-thriving.com", "channel": "self-hosted"},
            _DEV_KEY.private_key.the_pem,
            algorithm="EdDSA",
            headers={"kid": str(DEV_LICENSE_KID)},
        )
    )

    with pytest.raises(InvalidLicenseTokenError, match="missing something"):
        _verify(incomplete)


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

    verified = _verify(_dev_token(claims))

    assert verified.claims == claims


def test_claims_have_to_make_sense_together() -> None:
    """A hosted license is for a user, a self-hosted one for an instance."""
    good = _hosted_claims()
    with pytest.raises(InputValidationError, match="says which user"):
        LicenseClaims(**{**good.__dict__, "holder_user_ref_id": None})
    with pytest.raises(InputValidationError, match="hosted one"):
        LicenseClaims(**{**good.__dict__, "channel": LicenseChannel.SELF_HOSTED})
    instance = _instance_claims()
    with pytest.raises(InputValidationError, match="no user"):
        LicenseClaims(**{**instance.__dict__, "holder_user_ref_id": EntityId("1")})
    with pytest.raises(InputValidationError, match="self-hosted one"):
        LicenseClaims(**{**instance.__dict__, "channel": LicenseChannel.HOSTED})
    with pytest.raises(InputValidationError, match="end after it starts"):
        LicenseClaims(**{**instance.__dict__, "ends_at": _STARTS})
