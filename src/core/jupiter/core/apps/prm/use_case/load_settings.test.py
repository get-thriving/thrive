"""Tests for loading the settings of the PRM."""

from jupiter.core.apps.prm.root import MAX_CIRCLES_PER_PERSON
from jupiter.core.apps.prm.use_case.load_settings import (
    PersonLoadSettingsArgs,
    PersonLoadSettingsUseCase,
)
from jupiter.core.testing.world import World


async def test_the_settings_give_the_cap_on_circles(world: World) -> None:
    """A person is in at most that many."""
    result = await world.execute(PersonLoadSettingsUseCase, PersonLoadSettingsArgs())

    assert result.max_circles_per_person == MAX_CIRCLES_PER_PERSON
