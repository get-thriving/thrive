"""Tests for what a license says."""

import pytest
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.claims import LicenseClaims
from jupiter.core.licensing.invalid_license_token_error import InvalidLicenseTokenError
from jupiter.core.licensing.testing.builders import (
    LICENSE_STARTS,
    hosted_claims,
    instance_claims,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError


def test_claims_have_to_make_sense_together() -> None:
    """A hosted license is for a user, a self-hosted one for an instance."""
    good = hosted_claims()
    with pytest.raises(InputValidationError, match="says which user"):
        LicenseClaims(**{**good.__dict__, "holder_user_ref_id": None})
    with pytest.raises(InputValidationError, match="hosted one"):
        LicenseClaims(**{**good.__dict__, "channel": LicenseChannel.SELF_HOSTED})
    instance = instance_claims()
    with pytest.raises(InputValidationError, match="no user"):
        LicenseClaims(**{**instance.__dict__, "holder_user_ref_id": EntityId("1")})
    with pytest.raises(InputValidationError, match="self-hosted one"):
        LicenseClaims(**{**instance.__dict__, "channel": LicenseChannel.HOSTED})
    with pytest.raises(InputValidationError, match="end after it starts"):
        LicenseClaims(**{**instance.__dict__, "ends_at": LICENSE_STARTS})


def test_claims_go_into_a_token_and_back() -> None:
    """For both kinds of holder."""
    for claims in (hosted_claims(), instance_claims()):
        assert LicenseClaims.from_token_payload(claims.to_token_payload()) == claims


@pytest.mark.parametrize(
    ("change", "message"),
    [
        ({"holder": "someone"}, "unknown holder"),
        ({"licensee": "Ada"}, "missing something"),
        ({"seats": True}, "missing something"),
        ({"seats": "3"}, "missing something"),
        ({"jti": None, "channel": "nowhere"}, "missing something"),
    ],
)
def test_a_token_that_makes_no_sense_is_refused(
    change: dict[str, object], message: str
) -> None:
    """With what is wrong with it, as far as it can say."""
    payload = {**hosted_claims().to_token_payload(), **change}

    with pytest.raises(InvalidLicenseTokenError, match=message):
        LicenseClaims.from_token_payload(payload)
