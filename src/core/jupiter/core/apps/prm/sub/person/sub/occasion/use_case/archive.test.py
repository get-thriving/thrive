"""Tests for archiving an occasion."""

import pytest
from jupiter.core.apps.prm.sub.person.sub.occasion.use_case.archive import (
    OccasionArchiveArgs,
    OccasionArchiveUseCase,
)
from jupiter.core.apps.prm.testing.builders import (
    a_person,
    an_occasion,
    blocks_of,
    load_occasion,
    occasion_link,
    person_link,
    regen,
    tasks_of,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World


async def test_an_occasion_is_archived_with_its_tasks_and_blocks(world: World) -> None:
    """Its person stays."""
    grace = await a_person(world)
    birthday = await an_occasion(world, grace)
    await regen(world, grace)

    await world.execute(
        OccasionArchiveUseCase, OccasionArchiveArgs(ref_id=birthday.ref_id)
    )

    stored = await load_occasion(world, birthday)
    assert stored is not None
    assert stored.archived
    assert all(t.archived for t in await tasks_of(world, occasion_link(birthday)))
    assert all(b.archived for b in await blocks_of(world, birthday))


async def test_a_writer_of_the_person_archives_it_a_reader_cannot(
    world: World,
) -> None:
    """Shared with them."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    grace = await a_person(world)
    birthday = await an_occasion(world, grace)
    await invite(world, person_link(grace), bob, level=AccessLevel.WRITER)
    await invite(world, person_link(grace), carol)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            OccasionArchiveUseCase,
            OccasionArchiveArgs(ref_id=birthday.ref_id),
            as_user=carol,
        )
    await world.execute(
        OccasionArchiveUseCase, OccasionArchiveArgs(ref_id=birthday.ref_id), as_user=bob
    )

    stored = await load_occasion(world, birthday)
    assert stored is not None
    assert stored.archived
