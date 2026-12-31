"""Tests for changing which features a user has."""

from jupiter.core.features import UserFeature
from jupiter.core.testing.world import World
from jupiter.core.users.use_case.change_feature_flags import (
    UserChangeFeatureFlagsArgs,
    UserChangeFeatureFlagsUseCase,
)


async def test_a_feature_left_out_is_turned_off(world: World) -> None:
    """The set is the whole answer."""
    await world.execute(
        UserChangeFeatureFlagsUseCase,
        UserChangeFeatureFlagsArgs(feature_flags={UserFeature.GAMIFICATION}),
    )
    await world.execute(
        UserChangeFeatureFlagsUseCase, UserChangeFeatureFlagsArgs(feature_flags=set())
    )

    assert (await world.user()).feature_flags == {UserFeature.GAMIFICATION: False}


async def test_a_feature_named_is_turned_on(world: World) -> None:
    """A new user starts without it, and on it goes."""
    assert not (await world.user()).is_feature_available(UserFeature.GAMIFICATION)

    await world.execute(
        UserChangeFeatureFlagsUseCase,
        UserChangeFeatureFlagsArgs(feature_flags={UserFeature.GAMIFICATION}),
    )

    assert (await world.user()).is_feature_available(UserFeature.GAMIFICATION)
