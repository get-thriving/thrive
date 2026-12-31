"""Tests for changing which features a workspace has."""

import pytest
from jupiter.core.features import WorkspaceFeature
from jupiter.core.hosting import Hosting
from jupiter.core.testing.global_properties import make_global_properties
from jupiter.core.testing.world import MakeWorld, World
from jupiter.core.workspaces.use_case.change_feature_flags import (
    WorkspaceChangeFeatureFlagsArgs,
    WorkspaceChangeFeatureFlagsUseCase,
)
from jupiter.framework.errors import InputValidationError


async def test_the_features_named_are_on_and_the_rest_off(world: World) -> None:
    """The set is the whole answer: a feature left out is turned off."""
    await world.execute(
        WorkspaceChangeFeatureFlagsUseCase,
        WorkspaceChangeFeatureFlagsArgs(
            feature_flags={WorkspaceFeature.CHORES, WorkspaceFeature.METRICS}
        ),
    )

    flags = (await world.workspace()).feature_flags
    assert {feature for feature, on in flags.items() if on} == {
        WorkspaceFeature.CHORES,
        WorkspaceFeature.METRICS,
    }
    assert set(flags) == set(WorkspaceFeature)


@pytest.mark.parametrize("hosting", [Hosting.LOCAL, Hosting.HOSTED_GLOBAL])
async def test_what_the_instance_cannot_do_is_refused(
    make_world: MakeWorld, hosting: Hosting
) -> None:
    """Slack tasks cannot be turned on, and nothing changes."""
    async with make_world(
        global_properties=make_global_properties(hosting=hosting)
    ) as world:
        before = (await world.workspace()).feature_flags

        with pytest.raises(InputValidationError, match="slack-tasks"):
            await world.execute(
                WorkspaceChangeFeatureFlagsUseCase,
                WorkspaceChangeFeatureFlagsArgs(
                    feature_flags={WorkspaceFeature.SLACK_TASKS}
                ),
            )

        assert (await world.workspace()).feature_flags == before
