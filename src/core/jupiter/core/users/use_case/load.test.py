"""Tests for loading the user signed in."""

from jupiter.core.common.sub.images.sub.image.image_url import ImageUrl
from jupiter.core.common.sub.images.testing.builders import store_image, the_users_link
from jupiter.core.features import UserFeature
from jupiter.core.testing.world import World
from jupiter.core.users.testing.avatars import point_avatar_at
from jupiter.core.users.use_case.change_feature_flags import (
    UserChangeFeatureFlagsArgs,
    UserChangeFeatureFlagsUseCase,
)
from jupiter.core.users.use_case.load import UserLoadArgs, UserLoadUseCase


async def test_loads_the_user_with_their_scores(world: World) -> None:
    """With gamification on, the scores come along, at zero for a new user."""
    await world.execute(
        UserChangeFeatureFlagsUseCase,
        UserChangeFeatureFlagsArgs(feature_flags={UserFeature.GAMIFICATION}),
    )

    result = await world.execute(UserLoadUseCase, UserLoadArgs())

    assert result.user == await world.user()
    assert result.user_score_overview is not None
    assert result.user_score_overview.lifetime_score.total_score == 0
    assert result.user_score_history is not None
    assert result.user_streak_overview is not None
    assert result.user_streak_overview.any_task.current_run is None
    assert result.user_streak_history is not None


async def test_leaves_the_scores_out_without_gamification(world: World) -> None:
    """No game, no scores: a new user starts without it."""
    result = await world.execute(UserLoadUseCase, UserLoadArgs())

    assert result.user_score_overview is None
    assert result.user_score_history is None
    assert result.user_streak_overview is None
    assert result.user_streak_history is None


async def test_the_picture_is_drawn_until_one_is_chosen(world: World) -> None:
    """The drawn picture first, then the one in the store."""
    drawn = await world.execute(UserLoadUseCase, UserLoadArgs())
    image = await store_image(world, the_users_link(world), path="mine.webp")
    await point_avatar_at(world, image.ref_id)

    chosen = await world.execute(UserLoadUseCase, UserLoadArgs())

    assert drawn.user_avatar_url == ImageUrl(
        drawn.user.generated_avatar.avatar_as_data_url
    )
    assert chosen.user_avatar_url == ImageUrl("/images/avatars/mine.webp")
