"""Tests for loading the settings of metrics."""

import pytest
from jupiter.core.apps.metrics.use_case.load_settings import (
    MetricLoadSettingsArgs,
    MetricLoadSettingsResult,
    MetricLoadSettingsUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.use_case import UnavailableForContextError


async def test_there_are_no_settings_yet(world: World) -> None:
    """The result is empty."""
    result = await world.execute(MetricLoadSettingsUseCase, MetricLoadSettingsArgs())

    assert result == MetricLoadSettingsResult()


async def test_they_need_the_feature(world: World) -> None:
    """Without metrics there are none."""
    await world.set_workspace_feature(WorkspaceFeature.METRICS, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(MetricLoadSettingsUseCase, MetricLoadSettingsArgs())
