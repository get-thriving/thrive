"""Tests for gating use cases on the user's role."""

from types import SimpleNamespace
from typing import Any, cast

import pytest
from jupiter.core.config import (
    JupiterGlobalProperties,
    JupiterLoggedInMutationContext,
    JupiterLoggedInReadonlyContext,
)
from jupiter.core.hosting import Hosting
from jupiter.core.users.role import UserRole
from jupiter.framework.use_case import mutation_use_case, readonly_use_case


def _admin_only(decorator: Any) -> Any:
    @decorator(UserRole.ADMIN, exclude_globally=[Hosting.HOSTED_GLOBAL])
    class AdminOnlyUseCase:
        """A stand-in for an admin-only use case."""

    return AdminOnlyUseCase


ReadonlyAdminOnly = _admin_only(readonly_use_case)
MutationAdminOnly = _admin_only(mutation_use_case)


def _context(kind: Any, role: UserRole) -> Any:
    fields: dict[str, Any] = {
        "auth_token": SimpleNamespace(),
        "user": SimpleNamespace(role=role),
        "workspace": SimpleNamespace(),
    }
    if kind is JupiterLoggedInMutationContext:
        fields["domain_context"] = None
    return kind(**fields)


def _global_properties(hosting: Hosting) -> Any:
    return cast(Any, SimpleNamespace(hosting=hosting))


@pytest.mark.parametrize(
    ("kind", "use_case"),
    [
        (JupiterLoggedInReadonlyContext, ReadonlyAdminOnly),
        (JupiterLoggedInMutationContext, MutationAdminOnly),
    ],
)
class TestRoleGate:
    """Both logged-in contexts refuse by role."""

    def test_standard_user_is_refused(self, kind: Any, use_case: Any) -> None:
        """A standard user is refused, and told which role was needed."""
        context = _context(kind, UserRole.STANDARD)

        assert (
            context.allows(use_case.get_only_for_use_case_context()) == UserRole.ADMIN
        )

    def test_admin_is_allowed(self, kind: Any, use_case: Any) -> None:
        """An admin is let through."""
        context = _context(kind, UserRole.ADMIN)

        assert context.allows(use_case.get_only_for_use_case_context()) is None

    def test_role_inside_a_list_is_checked_too(self, kind: Any, use_case: Any) -> None:
        """A role given inside a list of requirements is checked as well."""
        assert _context(kind, UserRole.STANDARD).allows([[UserRole.ADMIN]]) == (
            UserRole.ADMIN
        )
        assert _context(kind, UserRole.ADMIN).allows([[UserRole.ADMIN]]) is None


@pytest.mark.parametrize("use_case", [ReadonlyAdminOnly, MutationAdminOnly])
class TestHostedExclusion:
    """Admin use cases are not there on hosted, whoever asks."""

    def test_refused_on_hosted_global(self, use_case: Any) -> None:
        """The deployment refuses it before any role is looked at."""
        properties = _global_properties(Hosting.HOSTED_GLOBAL)

        assert not JupiterGlobalProperties.allows(
            properties,
            use_case.get_only_for_globally(),
            use_case.get_excluded_globally(),
        )

    @pytest.mark.parametrize("hosting", [Hosting.SELF_HOSTED, Hosting.LOCAL])
    def test_available_on_instances(self, use_case: Any, hosting: Hosting) -> None:
        """Self-hosted and local deployments get them."""
        properties = _global_properties(hosting)

        assert JupiterGlobalProperties.allows(
            properties,
            use_case.get_only_for_globally(),
            use_case.get_excluded_globally(),
        )
