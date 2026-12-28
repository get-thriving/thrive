"""Tests for updating an occasion."""

from typing import Any

import pytest
from jupiter.core.apps.prm.sub.person.sub.occasion.name import OccasionName
from jupiter.core.apps.prm.sub.person.sub.occasion.use_case.update import (
    OccasionUpdateArgs,
    OccasionUpdateResult,
    OccasionUpdateUseCase,
)
from jupiter.core.apps.prm.testing.builders import (
    a_person,
    an_occasion,
    occasion_link,
    person_link,
    regen,
    tasks_of,
)
from jupiter.core.common.birthday import Birthday
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


async def _update(
    world: World, ref_id: EntityId, *, as_user: EntityId | None = None, **changes: Any
) -> OccasionUpdateResult:
    fields: dict[str, UpdateAction[Any]] = {
        name: UpdateAction.do_nothing()
        for name in (
            "name",
            "kind",
            "date",
            "schedulability",
            "scheduling_event_duration_mins",
            "scheduling_event_count",
        )
    }
    fields.update(
        {name: UpdateAction.change_to(value) for name, value in changes.items()}
    )
    return await world.execute(
        OccasionUpdateUseCase,
        OccasionUpdateArgs(ref_id=ref_id, **fields),
        as_user=as_user,
    )


async def test_a_change_leaves_its_tasks_and_blocks_pending(world: World) -> None:
    """They wait for a sync (ADR 0029)."""
    grace = await a_person(world)
    birthday = await an_occasion(world, grace)
    await regen(world, grace)
    before = sorted(
        t.due_date for t in await tasks_of(world, occasion_link(birthday)) if t.due_date
    )

    result = await _update(world, birthday.ref_id, date=Birthday.build(1, 11))

    assert result.updated_occasion.is_sync_pending
    assert (
        sorted(
            t.due_date
            for t in await tasks_of(world, occasion_link(birthday))
            if t.due_date
        )
        == before
    )


async def test_a_writer_of_the_person_updates_it_a_reader_cannot(
    world: World,
) -> None:
    """Shared with them."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    grace = await a_person(world)
    birthday = await an_occasion(world, grace)
    await invite(world, person_link(grace), bob, level=AccessLevel.WRITER)
    await invite(world, person_link(grace), carol)

    renamed = await _update(
        world, birthday.ref_id, name=OccasionName("Name day"), as_user=bob
    )
    assert str(renamed.updated_occasion.name) == "Name day"
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, birthday.ref_id, name=OccasionName("X"), as_user=carol)
