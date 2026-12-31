"""Tests for getting a token to follow the progress of a mutation."""

from jupiter.core.application.use_case.load_progress_reporter_token import (
    LoadProgressReporterTokenArgs,
    LoadProgressReporterTokenUseCase,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.testing.world import World


async def test_the_token_is_for_the_user_and_for_progress_only(world: World) -> None:
    """It does not sign anyone in."""
    result = await world.execute(
        LoadProgressReporterTokenUseCase, LoadProgressReporterTokenArgs()
    )

    token = result.progress_reporter_token_ext
    assert token != world.auth_token_ext()
    stamper = world.use_case(LoadProgressReporterTokenUseCase)._auth_token_stamper
    assert stamper.verify_auth_token_progress_reporter(token).user_ref_id == (
        world.user_ref_id
    )


async def test_each_user_gets_their_own(world: World) -> None:
    """Bob's token is Bob's."""
    bob = await another_user(world, "Bob")

    result = await world.execute(
        LoadProgressReporterTokenUseCase, LoadProgressReporterTokenArgs(), as_user=bob
    )

    stamper = world.use_case(LoadProgressReporterTokenUseCase)._auth_token_stamper
    verified = stamper.verify_auth_token_progress_reporter(
        result.progress_reporter_token_ext
    )
    assert verified.user_ref_id == bob
