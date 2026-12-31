"""Tests for removing a person."""

import pytest
from jupiter.core.apps.prm.sub.person.use_case.remove import (
    PersonRemoveArgs,
    PersonRemoveUseCase,
)
from jupiter.core.apps.prm.testing.builders import (
    a_circle,
    a_person,
    circles_of,
    load_person,
    person_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World


async def test_a_person_is_removed_from_their_circles(world: World) -> None:
    """And is gone."""
    friends = await a_circle(world)
    grace = await a_person(world, circles=[friends])

    await world.execute(PersonRemoveUseCase, PersonRemoveArgs(ref_id=grace.ref_id))

    assert await load_person(world, grace) is None
    assert await circles_of(world, grace) == set()


async def test_a_writer_removes_a_shared_person_from_the_owners_circles(
    world: World,
) -> None:
    """Which are in the owner's PRM, not theirs; a reader cannot remove."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    friends = await a_circle(world)
    grace = await a_person(world, circles=[friends])
    await invite(world, person_link(grace), bob, level=AccessLevel.WRITER)
    await invite(world, person_link(grace), carol)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            PersonRemoveUseCase, PersonRemoveArgs(ref_id=grace.ref_id), as_user=carol
        )
    await world.execute(
        PersonRemoveUseCase, PersonRemoveArgs(ref_id=grace.ref_id), as_user=bob
    )

    assert await load_person(world, grace) is None
    assert await circles_of(world, grace) == set()
