"""Tests for loading the settings of email tasks."""

import pytest
from jupiter.core.push_integrations.sub.email.use_case.load_settings import (
    EmailTaskLoadSettingsArgs,
    EmailTaskLoadSettingsResult,
    EmailTaskLoadSettingsUseCase,
)
from jupiter.core.push_integrations.testing.builders import with_push_integrations
from jupiter.core.testing.world import World
from jupiter.framework.use_case import UnavailableForContextError


async def test_there_are_no_settings_yet(world: World) -> None:
    """The result is empty."""
    await with_push_integrations(world)

    result = await world.execute(
        EmailTaskLoadSettingsUseCase, EmailTaskLoadSettingsArgs()
    )

    assert result == EmailTaskLoadSettingsResult()


async def test_email_tasks_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    with pytest.raises(UnavailableForContextError):
        await world.execute(EmailTaskLoadSettingsUseCase, EmailTaskLoadSettingsArgs())
