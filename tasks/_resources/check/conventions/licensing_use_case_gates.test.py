"""The license pages are for admins of an instance, and making a license by hand is for developers (ADR 0024)."""

from typing import Any

import pytest
from jupiter.core.admin.use_case.load_license import AdminLoadLicenseUseCase
from jupiter.core.admin.use_case.load_license_info import AdminLoadLicenseInfoUseCase
from jupiter.core.env import Env
from jupiter.core.hosting import Hosting
from jupiter.core.licensing.use_case.upload_license import UploadLicenseUseCase
from jupiter.core.test_helper.use_case.issue_manual_license import (
    IssueManualLicenseUseCase,
)
from jupiter.core.testing.global_properties import make_global_properties
from jupiter.core.users.role import UserRole


# Uploading and seeing the license is for admins of an instance.
@pytest.mark.parametrize(
    "use_case",
    [UploadLicenseUseCase, AdminLoadLicenseInfoUseCase, AdminLoadLicenseUseCase],
)
def test_they_are_for_admins_and_not_for_hosted(use_case: Any) -> None:
    """Hosted has no admins, and a license page would mean nothing there."""
    assert tuple(use_case.get_only_for_use_case_context() or ()) == (UserRole.ADMIN,)
    for hosting, expected in (
        (Hosting.HOSTED_GLOBAL, False),
        (Hosting.SELF_HOSTED, True),
        (Hosting.LOCAL, True),
    ):
        assert (
            make_global_properties(hosting=hosting).allows(
                use_case.get_only_for_globally(),
                use_case.get_excluded_globally(),
            )
            == expected
        )


def test_making_a_license_by_hand_is_a_test_helper_for_admins() -> None:
    """It is there everywhere but in production, for admins."""
    use_case = IssueManualLicenseUseCase
    assert tuple(use_case.get_only_for_use_case_context() or ()) == (UserRole.ADMIN,)
    for env, expected in (
        (Env.PRODUCTION, False),
        (Env.STAGING, True),
        (Env.LOCAL, True),
    ):
        assert (
            make_global_properties(env=env).allows(
                use_case.get_only_for_globally(),
                use_case.get_excluded_globally(),
            )
            == expected
        )
