"""Tests for loading an occasion."""

import pytest
from jupiter.core.apps.prm.sub.person.sub.occasion.use_case.archive import (
    OccasionArchiveArgs,
    OccasionArchiveUseCase,
)
from jupiter.core.apps.prm.sub.person.sub.occasion.use_case.load import (
    OccasionLoadArgs,
    OccasionLoadUseCase,
)
from jupiter.core.apps.prm.testing.builders import (
    a_person,
    an_occasion,
    occasion_link,
    person_link,
    regen,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_an_occasion_is_loaded_with_what_hangs_off_it(world: World) -> None:
    """Its note, tags, blocks and the latest of its tasks."""
    grace = await a_person(world)
    birthday = await an_occasion(world, grace)
    await dress_up(world, occasion_link(birthday), contact=False, location=False)
    await regen(world, grace)

    result = await world.execute(
        OccasionLoadUseCase,
        OccasionLoadArgs(ref_id=birthday.ref_id, allow_archived=False),
    )

    assert result.occasion.ref_id == birthday.ref_id
    assert result.note is not None
    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert len(result.occasion_time_event_blocks) == 5
    assert len(result.occasion_tasks) == 5


async def test_an_archived_occasion_is_loaded_only_when_asked(world: World) -> None:
    """As archived."""
    grace = await a_person(world)
    birthday = await an_occasion(world, grace)
    await world.execute(
        OccasionArchiveUseCase, OccasionArchiveArgs(ref_id=birthday.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            OccasionLoadUseCase,
            OccasionLoadArgs(ref_id=birthday.ref_id, allow_archived=False),
        )
    result = await world.execute(
        OccasionLoadUseCase,
        OccasionLoadArgs(ref_id=birthday.ref_id, allow_archived=True),
    )
    assert result.occasion.archived


async def test_a_reader_of_the_person_loads_it_a_stranger_cannot(
    world: World,
) -> None:
    """Shared with them."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    grace = await a_person(world)
    birthday = await an_occasion(world, grace)
    await invite(world, person_link(grace), bob)

    result = await world.execute(
        OccasionLoadUseCase,
        OccasionLoadArgs(ref_id=birthday.ref_id, allow_archived=False),
        as_user=bob,
    )

    assert result.occasion.ref_id == birthday.ref_id
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            OccasionLoadUseCase,
            OccasionLoadArgs(ref_id=birthday.ref_id, allow_archived=False),
            as_user=carol,
        )
