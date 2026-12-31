"""Tests for removing an occasion."""

import pytest
from jupiter.core.apps.prm.sub.person.sub.occasion.use_case.remove import (
    OccasionRemoveArgs,
    OccasionRemoveUseCase,
)
from jupiter.core.apps.prm.testing.builders import (
    a_person,
    an_occasion,
    load_occasion,
    load_person,
    occasion_link,
    regen,
    tasks_of,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.testing.world import World


async def test_an_occasion_is_removed_with_its_tasks(world: World) -> None:
    """Its person stays."""
    grace = await a_person(world)
    birthday = await an_occasion(world, grace)
    await regen(world, grace)

    await world.execute(
        OccasionRemoveUseCase, OccasionRemoveArgs(ref_id=birthday.ref_id)
    )

    assert await load_occasion(world, birthday) is None
    assert await tasks_of(world, occasion_link(birthday)) == []
    assert await load_person(world, grace) is not None


async def test_a_stranger_cannot_remove_it(world: World) -> None:
    """Only who can write the person."""
    bob = await another_user(world)
    grace = await a_person(world)
    birthday = await an_occasion(world, grace)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            OccasionRemoveUseCase,
            OccasionRemoveArgs(ref_id=birthday.ref_id),
            as_user=bob,
        )
