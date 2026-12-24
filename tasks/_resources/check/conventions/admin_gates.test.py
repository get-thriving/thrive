"""Every admin use case is for admins on instances, and for nobody on hosted (ADR 0023)."""

import inspect
from typing import Any

import jupiter.core.admin.use_case as use_case_package
import pytest
from jupiter.core.admin.use_case.create_invite import AdminCreateInviteUseCase
from jupiter.core.admin.use_case.find_invites import AdminFindInvitesUseCase
from jupiter.core.admin.use_case.find_users import AdminFindUsersUseCase
from jupiter.core.admin.use_case.load_invite import AdminLoadInviteUseCase
from jupiter.core.admin.use_case.load_license import AdminLoadLicenseUseCase
from jupiter.core.admin.use_case.load_license_info import AdminLoadLicenseInfoUseCase
from jupiter.core.admin.use_case.load_user import AdminLoadUserUseCase
from jupiter.core.admin.use_case.promote_to_admin import PromoteToAdminUseCase
from jupiter.core.admin.use_case.remove_user import AdminRemoveUserUseCase
from jupiter.core.admin.use_case.revoke_invite import AdminRevokeInviteUseCase
from jupiter.core.config import JupiterGlobalProperties
from jupiter.core.hosting import Hosting
from jupiter.core.testing.global_properties import make_global_properties
from jupiter.core.testing.logged_in_context import (
    make_mutation_context,
    make_readonly_context,
)
from jupiter.core.users.role import UserRole
from jupiter.core.users.testing.builders import local_user

ADMIN_USE_CASES = [
    AdminFindUsersUseCase,
    AdminLoadUserUseCase,
    AdminCreateInviteUseCase,
    AdminFindInvitesUseCase,
    AdminLoadInviteUseCase,
    AdminLoadLicenseInfoUseCase,
    AdminLoadLicenseUseCase,
    AdminRevokeInviteUseCase,
    AdminRemoveUserUseCase,
    PromoteToAdminUseCase,
]


def _global_properties(hosting: Hosting) -> JupiterGlobalProperties:
    return make_global_properties(hosting=hosting)


def test_every_admin_use_case_is_in_the_list() -> None:
    """A new use case cannot be added to the admin package without being covered here."""
    found = {
        member
        for _, module in inspect.getmembers(use_case_package, inspect.ismodule)
        for _, member in inspect.getmembers(module, inspect.isclass)
        if member.__name__.endswith("UseCase") and member.__module__ == module.__name__
    }

    assert found == set(ADMIN_USE_CASES)


# Admin use cases are for admins on instances, and nobody on hosted.
@pytest.mark.parametrize("use_case", ADMIN_USE_CASES)
def test_asks_for_the_admin_role(use_case: Any) -> None:
    """The annotation asks for the admin role, and nothing else."""
    assert tuple(use_case.get_only_for_use_case_context()) == (UserRole.ADMIN,)


@pytest.mark.parametrize("use_case", ADMIN_USE_CASES)
def test_standard_user_is_refused(use_case: Any) -> None:
    """A standard user is refused."""
    for context in (
        make_mutation_context(local_user("1", UserRole.STANDARD)),
        make_readonly_context(local_user("1", UserRole.STANDARD)),
    ):
        assert (
            context.allows(use_case.get_only_for_use_case_context()) == UserRole.ADMIN
        )


@pytest.mark.parametrize("use_case", ADMIN_USE_CASES)
def test_admin_is_allowed(use_case: Any) -> None:
    """An admin is let through."""
    for context in (
        make_mutation_context(local_user("1", UserRole.ADMIN)),
        make_readonly_context(local_user("1", UserRole.ADMIN)),
    ):
        assert context.allows(use_case.get_only_for_use_case_context()) is None


@pytest.mark.parametrize("use_case", ADMIN_USE_CASES)
def test_absent_on_hosted(use_case: Any) -> None:
    """Hosted refuses it, whoever asks."""
    assert not _global_properties(Hosting.HOSTED_GLOBAL).allows(
        use_case.get_only_for_globally(),
        use_case.get_excluded_globally(),
    )
    assert _global_properties(Hosting.SELF_HOSTED).allows(
        use_case.get_only_for_globally(),
        use_case.get_excluded_globally(),
    )
