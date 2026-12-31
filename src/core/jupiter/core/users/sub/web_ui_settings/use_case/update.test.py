"""Tests for changing the web UI settings of the user signed in."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import World
from jupiter.core.users.sub.web_ui_settings.color_scheme import ColorScheme
from jupiter.core.users.sub.web_ui_settings.default_key_bindings import (
    default_key_bindings,
)
from jupiter.core.users.sub.web_ui_settings.keyboard_action import KeyboardAction
from jupiter.core.users.sub.web_ui_settings.use_case.load import (
    WebUiSettingsLoadArgs,
    WebUiSettingsLoadUseCase,
)
from jupiter.core.users.sub.web_ui_settings.use_case.update import (
    WebUiSettingsUpdateArgs,
    WebUiSettingsUpdateUseCase,
)
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction


async def test_changes_what_is_asked_and_keeps_the_rest(world: World) -> None:
    """Dark colours, the same rail and keys, and it sticks."""
    result = await world.execute(
        WebUiSettingsUpdateUseCase,
        WebUiSettingsUpdateArgs(
            color_scheme=UpdateAction.change_to(ColorScheme.DARK),
            use_expanded_rail=UpdateAction.do_nothing(),
            key_bindings=UpdateAction.do_nothing(),
        ),
    )
    loaded = await world.execute(WebUiSettingsLoadUseCase, WebUiSettingsLoadArgs())

    assert result.updated_web_ui_settings.color_scheme == ColorScheme.DARK
    assert loaded.web_ui_settings == result.updated_web_ui_settings
    assert not loaded.web_ui_settings.use_expanded_rail
    assert loaded.web_ui_settings.key_bindings == default_key_bindings()


async def test_swapping_two_keys_is_saved(world: World) -> None:
    """A whole set of keys, with two traded, replaces the old one."""
    keys = default_key_bindings()
    keys[KeyboardAction.COLUMN_PREVIOUS], keys[KeyboardAction.COLUMN_NEXT] = (
        keys[KeyboardAction.COLUMN_NEXT],
        keys[KeyboardAction.COLUMN_PREVIOUS],
    )

    await world.execute(
        WebUiSettingsUpdateUseCase,
        WebUiSettingsUpdateArgs(
            color_scheme=UpdateAction.do_nothing(),
            use_expanded_rail=UpdateAction.change_to(True),
            key_bindings=UpdateAction.change_to(keys),
        ),
    )
    loaded = await world.execute(WebUiSettingsLoadUseCase, WebUiSettingsLoadArgs())

    assert loaded.web_ui_settings.key_bindings == keys
    assert loaded.web_ui_settings.use_expanded_rail


async def test_two_actions_on_one_key_is_refused(world: World) -> None:
    """Nothing is saved when the keys clash."""
    keys = default_key_bindings()
    keys[KeyboardAction.COLUMN_PREVIOUS] = keys[KeyboardAction.COLUMN_NEXT]

    with pytest.raises(InputValidationError, match="on both"):
        await world.execute(
            WebUiSettingsUpdateUseCase,
            WebUiSettingsUpdateArgs(
                color_scheme=UpdateAction.change_to(ColorScheme.DARK),
                use_expanded_rail=UpdateAction.do_nothing(),
                key_bindings=UpdateAction.change_to(keys),
            ),
        )
    loaded = await world.execute(WebUiSettingsLoadUseCase, WebUiSettingsLoadArgs())

    assert loaded.web_ui_settings.color_scheme == ColorScheme.SYSTEM


async def test_changes_only_the_users_own(world: World) -> None:
    """Grace going dark leaves Ada's as they were."""
    grace_ref_id, _ = await world.sign_up(EmailAddress("grace@example.com"))

    await world.execute(
        WebUiSettingsUpdateUseCase,
        WebUiSettingsUpdateArgs(
            color_scheme=UpdateAction.change_to(ColorScheme.DARK),
            use_expanded_rail=UpdateAction.do_nothing(),
            key_bindings=UpdateAction.do_nothing(),
        ),
        as_user=grace_ref_id,
    )
    adas = await world.execute(WebUiSettingsLoadUseCase, WebUiSettingsLoadArgs())

    assert adas.web_ui_settings.color_scheme == ColorScheme.SYSTEM
