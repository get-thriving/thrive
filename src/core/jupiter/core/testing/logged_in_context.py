"""Contexts of a logged-in user, for calling a use case's body by hand in a test."""

from types import SimpleNamespace

from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterLoggedInReadonlyContext,
)
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext


def make_mutation_context(
    user: User, domain_context: DomainContext | None = None
) -> JupiterLoggedInMutationContext:
    """The context of a mutation by ``user``, in a workspace with ref id 900.

    It happens at the tests' time, unless ``domain_context`` says otherwise.
    """
    return JupiterLoggedInMutationContext(
        domain_context=domain_context or make_domain_context(),
        auth_token=SimpleNamespace(),  # type: ignore[arg-type]
        user=user,
        workspace=SimpleNamespace(ref_id=EntityId("900")),  # type: ignore[arg-type]
    )


def make_readonly_context(user: User) -> JupiterLoggedInReadonlyContext:
    """The context of a read by ``user``."""
    return JupiterLoggedInReadonlyContext(
        auth_token=SimpleNamespace(),  # type: ignore[arg-type]
        user=user,
        workspace=SimpleNamespace(),  # type: ignore[arg-type]
    )
