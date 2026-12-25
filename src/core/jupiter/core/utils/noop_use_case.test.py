"""Tests for the use case that does nothing."""

from jupiter.core.testing.world import World
from jupiter.core.utils.noop_use_case import NoOpArgs, NoOpUseCase


async def test_it_does_nothing_for_a_logged_in_user(world: World) -> None:
    """And it fails in no way."""
    await world.execute(NoOpUseCase, NoOpArgs())
