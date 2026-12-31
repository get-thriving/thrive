"""Tests for a developer making a license file to try uploading."""

from typing import Any

import pytest
from jupiter.core.config import build_trusted_public_keys
from jupiter.core.env import Env
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.duration_days import LicenseDurationDays
from jupiter.core.licensing.grace_days import LicenseGraceDays
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.signing_key import LicenseSigningKey
from jupiter.core.licensing.testing.sqlite_world import (
    NOW,
    SIGNING_KEY,
    LicensingWorld,
    days,
    licensing_use_case,
    run_in_licensing_world,
)
from jupiter.core.licensing.verified_license import VerifiedLicense
from jupiter.core.test_helper.use_case.issue_manual_license import (
    IssueManualLicenseArgs,
    IssueManualLicenseUseCase,
)
from jupiter.core.testing.logged_in_context import make_readonly_context
from jupiter.framework.errors import InputValidationError


def _issue(key: LicenseSigningKey | None) -> Any:
    async def scenario(world_: LicensingWorld) -> Any:
        admin = await world_.user(5)
        return await licensing_use_case(IssueManualLicenseUseCase, key=key)._execute(
            make_readonly_context(admin),
            IssueManualLicenseArgs(
                seats=LicenseSeats(7),
                duration_days=LicenseDurationDays(90),
                grace_days=LicenseGraceDays(14),
                licensee_name=LicenseeName("The Smiths"),
                licensee_email=None,
            ),
        )

    return run_in_licensing_world(scenario)


# A developer makes a license file to try uploading.
def test_it_signs_a_self_hosted_license_that_verifies() -> None:
    """What comes out is what an upload accepts, with what was asked for."""
    result = _issue(SIGNING_KEY)

    verified = VerifiedLicense.from_license_text(
        result.token, build_trusted_public_keys(Env.LOCAL, SIGNING_KEY)
    )
    claims = verified.claims
    assert claims.channel == LicenseChannel.SELF_HOSTED
    assert claims.holder_kind == LicenseHolderKind.INSTANCE
    assert claims.seats == LicenseSeats(7)
    assert claims.starts_at == NOW
    assert claims.ends_at == days(90)
    assert claims.grace_days == LicenseGraceDays(14)
    assert claims.licensee_name == LicenseeName("The Smiths")


def test_it_says_so_when_there_is_nothing_to_sign_with() -> None:
    """With no key, the message tells a developer what to do."""
    with pytest.raises(InputValidationError, match="LICENSE_SIGNING_PRIVATE_KEY"):
        _issue(None)
