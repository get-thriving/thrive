"""Tests for the auth provider an instance really uses."""

import pytest
from jupiter.core.backend_blend import JupiterAuthProvider
from jupiter.core.config import effective_auth_provider
from jupiter.core.hosting import Hosting


@pytest.mark.parametrize("configured", list(JupiterAuthProvider))
def test_self_hosted_signs_in_with_a_password_only(
    configured: JupiterAuthProvider,
) -> None:
    """Google and Apple are not for self-hosted, whatever it was set to."""
    assert (
        effective_auth_provider(configured, Hosting.SELF_HOSTED)
        == JupiterAuthProvider.LOCAL
    )


@pytest.mark.parametrize("hosting", [Hosting.HOSTED_GLOBAL, Hosting.LOCAL])
@pytest.mark.parametrize("configured", list(JupiterAuthProvider))
def test_hosted_and_local_use_what_they_were_set_to(
    configured: JupiterAuthProvider, hosting: Hosting
) -> None:
    """Nothing changes where Google and Apple are meant to work."""
    assert effective_auth_provider(configured, hosting) == configured
