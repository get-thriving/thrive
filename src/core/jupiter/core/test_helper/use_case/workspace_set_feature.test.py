"""Tests for a test turning a feature of its workspace on or off."""

from jupiter.core.env import Env
from jupiter.core.features import WorkspaceFeature
from jupiter.core.test_helper.use_case.workspace_set_feature import (
    WorkspaceSetFeatureArgs,
    WorkspaceSetFeatureUseCase,
)
from jupiter.core.testing.world import World


async def test_a_feature_is_turned_off_and_on(world: World) -> None:
    """And nothing else changes."""
    before = (await world.workspace()).feature_flags
    assert before[WorkspaceFeature.HABITS]

    await world.execute(
        WorkspaceSetFeatureUseCase,
        WorkspaceSetFeatureArgs(feature=WorkspaceFeature.HABITS, value=False),
    )
    off = (await world.workspace()).feature_flags
    await world.execute(
        WorkspaceSetFeatureUseCase,
        WorkspaceSetFeatureArgs(feature=WorkspaceFeature.HABITS, value=True),
    )

    assert off == {**before, WorkspaceFeature.HABITS: False}
    assert (await world.workspace()).feature_flags == before


def test_is_not_in_production() -> None:
    """It is for tests."""
    assert WorkspaceSetFeatureUseCase.get_excluded_globally() == [Env.PRODUCTION]
