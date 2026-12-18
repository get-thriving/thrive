"""Invites and the first user are for instances, the open ways of signing up for hosted (ADR 0023)."""

from types import SimpleNamespace
from typing import Any

import pytest
from jupiter.core.application.use_case.init import InitUseCase
from jupiter.core.application.use_case.init_create_first_user import (
    InitCreateFirstUserUseCase,
)
from jupiter.core.application.use_case.init_create_user_invite import (
    InitCreateUserInviteUseCase,
)
from jupiter.core.application.use_case.init_create_user_local import (
    InitCreateUserLocalUseCase,
)
from jupiter.core.application.use_case.init_create_user_or_login_apple import (
    InitCreateUserOrLoginAppleUseCase,
)
from jupiter.core.application.use_case.init_create_user_or_login_apple_native import (
    InitCreateUserOrLoginAppleNativeUseCase,
)
from jupiter.core.application.use_case.init_create_user_or_login_google import (
    InitCreateUserOrLoginGoogleUseCase,
)
from jupiter.core.application.use_case.init_create_user_or_login_google_native import (
    InitCreateUserOrLoginGoogleNativeUseCase,
)
from jupiter.core.application.use_case.init_load_user_invite import (
    InitLoadUserInviteUseCase,
)
from jupiter.core.config import JupiterGlobalProperties
from jupiter.core.hosting import Hosting
from jupiter.core.testing.bare_use_case import bare_use_case


def _global_props(hosting: Hosting) -> Any:
    return SimpleNamespace(hosting=hosting)


def _allowed(use_case: Any, hosting: Hosting) -> bool:
    return JupiterGlobalProperties.allows(
        _global_props(hosting),  # type: ignore[arg-type]
        use_case.get_only_for_globally(),
        use_case.get_excluded_globally(),
    )


# Invites and the first user are for self-hosted, the open ways for hosted.
@pytest.mark.parametrize(
    "use_case",
    [
        InitCreateFirstUserUseCase,
        InitCreateUserInviteUseCase,
        InitLoadUserInviteUseCase,
    ],
)
def test_invite_ways_are_not_for_hosted(use_case: Any) -> None:
    """Hosted has open sign-up, and no admins of its own."""
    assert not _allowed(use_case, Hosting.HOSTED_GLOBAL)
    assert _allowed(use_case, Hosting.SELF_HOSTED)
    assert _allowed(use_case, Hosting.LOCAL)


@pytest.mark.parametrize(
    "use_case",
    [
        InitCreateUserLocalUseCase,
        InitUseCase,
        InitCreateUserOrLoginGoogleUseCase,
        InitCreateUserOrLoginGoogleNativeUseCase,
        InitCreateUserOrLoginAppleUseCase,
        InitCreateUserOrLoginAppleNativeUseCase,
    ],
)
def test_open_ways_are_not_for_self_hosted(use_case: Any) -> None:
    """A self-hosted instance is not open to just anyone."""
    assert not _allowed(use_case, Hosting.SELF_HOSTED)
    assert _allowed(use_case, Hosting.HOSTED_GLOBAL)
    assert _allowed(use_case, Hosting.LOCAL)


def test_a_use_case_that_is_not_allowed_says_so() -> None:
    """The WebAPI doesn't offer the ones it reports as not allowed."""
    use_case = bare_use_case(
        InitCreateUserLocalUseCase,
        _global_properties=SimpleNamespace(
            allows=lambda only, excluded: JupiterGlobalProperties.allows(
                _global_props(Hosting.SELF_HOSTED),  # type: ignore[arg-type]
                only,
                excluded,
            )
        ),
    )

    assert not use_case.is_allowed_globally
