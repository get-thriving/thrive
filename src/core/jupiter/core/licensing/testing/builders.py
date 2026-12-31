"""Builders for licenses: claims, keys and tokens, as tests need them."""

from typing import Final

from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.rsa import (
    generate_private_key as rsa_generate_private_key,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.config import build_trusted_public_keys
from jupiter.core.env import Env
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.claims import LicenseClaims
from jupiter.core.licensing.grace_days import LicenseGraceDays
from jupiter.core.licensing.holder_kind import LicenseHolderKind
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

LICENSE_STARTS: Final[Timestamp] = Timestamp.from_unix_timestamp(1_800_000_000)
LICENSE_ENDS: Final[Timestamp] = Timestamp.from_unix_timestamp(
    1_800_000_000 + 365 * 24 * 3600
)

# What a developer's machine signs with, made up for the tests.
DEV_LICENSE_KID: Final[LicenseKid] = LicenseKid("dev-1")
DEV_SIGNING_KEY: Final[LicenseSigningKey] = LicenseSigningKey(
    kid=DEV_LICENSE_KID, private_key=LicensePrivateKey.generate()
)


def instance_claims() -> LicenseClaims:
    """A year's self-hosted license for an instance of five seats."""
    return LicenseClaims(
        jti=LicenseJti.new_jti(),
        channel=LicenseChannel.SELF_HOSTED,
        holder_kind=LicenseHolderKind.INSTANCE,
        holder_user_ref_id=None,
        seats=LicenseSeats(5),
        starts_at=LICENSE_STARTS,
        ends_at=LICENSE_ENDS,
        grace_days=LicenseGraceDays(30),
        licensee_name=LicenseeName("The Smiths"),
        licensee_email=EmailAddress("smith@example.com"),
    )


def hosted_claims() -> LicenseClaims:
    """A year's hosted license for user 42."""
    return LicenseClaims(
        jti=LicenseJti.new_jti(),
        channel=LicenseChannel.HOSTED,
        holder_kind=LicenseHolderKind.USER,
        holder_user_ref_id=EntityId("42"),
        seats=LicenseSeats(1),
        starts_at=LICENSE_STARTS,
        ends_at=LICENSE_ENDS,
        grace_days=LicenseGraceDays(15),
        licensee_name=None,
        licensee_email=None,
    )


def dev_token(claims: LicenseClaims) -> LicenseTokenText:
    """The claims, signed with the developer's key."""
    return LicenseTokenText.from_claims(claims, DEV_SIGNING_KEY)


def verify_license(token: LicenseTokenText, env: Env = Env.LOCAL) -> VerifiedLicense:
    """Verify a token with the keys a build for `env` trusts, the dev key given."""
    return VerifiedLicense.from_license_text(
        token, build_trusted_public_keys(env, DEV_SIGNING_KEY)
    )


def rsa_pems() -> tuple[str, str]:
    """An RSA key pair, private and public: real keys, but not ones we use."""
    rsa = rsa_generate_private_key(public_exponent=65537, key_size=2048)
    private_pem = rsa.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()
    public_pem = (
        rsa.public_key()
        .public_bytes(
            serialization.Encoding.PEM,
            serialization.PublicFormat.SubjectPublicKeyInfo,
        )
        .decode()
    )
    return private_pem, public_pem
