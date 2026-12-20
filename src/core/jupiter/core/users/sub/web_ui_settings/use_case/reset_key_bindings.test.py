"""Tests for putting the keys of the user signed in back to the defaults."""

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
from jupiter.core.users.sub.web_ui_settings.use_case.reset_key_bindings import (
    WebUiSettingsResetKeyBindingsArgs,
    WebUiSettingsResetKeyBindingsUseCase,
)
from jupiter.core.users.sub.web_ui_settings.use_case.update import (
    WebUiSettingsUpdateArgs,
    WebUiSettingsUpdateUseCase,
)
from jupiter.framework.update_action import UpdateAction


async def test_puts_the_keys_back_and_keeps_the_rest(world: World) -> None:
    """Only the keys are reset."""
    keys = default_key_bindings()
    keys[KeyboardAction.COLUMN_PREVIOUS], keys[KeyboardAction.COLUMN_NEXT] = (
        keys[KeyboardAction.COLUMN_NEXT],
        keys[KeyboardAction.COLUMN_PREVIOUS],
    )
    await world.execute(
        WebUiSettingsUpdateUseCase,
        WebUiSettingsUpdateArgs(
            color_scheme=UpdateAction.change_to(ColorScheme.LIGHT),
            use_expanded_rail=UpdateAction.do_nothing(),
            key_bindings=UpdateAction.change_to(keys),
        ),
    )

    result = await world.execute(
        WebUiSettingsResetKeyBindingsUseCase, WebUiSettingsResetKeyBindingsArgs()
    )
    loaded = await world.execute(WebUiSettingsLoadUseCase, WebUiSettingsLoadArgs())

    assert result.updated_web_ui_settings.key_bindings == default_key_bindings()
    assert loaded.web_ui_settings == result.updated_web_ui_settings
    assert loaded.web_ui_settings.color_scheme == ColorScheme.LIGHT
