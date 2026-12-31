"""Tests for loading the web UI settings of the user signed in."""

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import World
from jupiter.core.users.sub.web_ui_settings.color_scheme import ColorScheme
from jupiter.core.users.sub.web_ui_settings.default_key_bindings import (
    default_key_bindings,
)
from jupiter.core.users.sub.web_ui_settings.use_case.load import (
    WebUiSettingsLoadArgs,
    WebUiSettingsLoadUseCase,
)


async def test_a_new_user_has_the_starting_settings(world: World) -> None:
    """The system's colours, a narrow rail, the default keys."""
    result = await world.execute(WebUiSettingsLoadUseCase, WebUiSettingsLoadArgs())

    settings = result.web_ui_settings
    assert settings.user.ref_id == world.user_ref_id
    assert settings.color_scheme == ColorScheme.SYSTEM
    assert not settings.use_expanded_rail
    assert settings.key_bindings == default_key_bindings()


async def test_each_user_gets_their_own(world: World) -> None:
    """Grace's settings are Grace's."""
    grace_ref_id, _ = await world.sign_up(EmailAddress("grace@example.com"))

    result = await world.execute(
        WebUiSettingsLoadUseCase, WebUiSettingsLoadArgs(), as_user=grace_ref_id
    )

    assert result.web_ui_settings.user.ref_id == grace_ref_id
