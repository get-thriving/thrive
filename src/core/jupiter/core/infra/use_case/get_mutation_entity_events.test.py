"""Tests for what a mutation did to entities."""

import pytest
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.infra.testing.builders import a_todo_renamed, mutations_of
from jupiter.core.infra.use_case.get_mutation_entity_events import (
    GetMutationEntityEventsArgs,
    GetMutationEntityEventsResult,
    GetMutationEntityEventsUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.storage.repository import EntityNotFoundError


async def _events_of(
    world: World, mutation_id: MutationId, as_user: EntityId | None = None
) -> GetMutationEntityEventsResult:
    return await world.execute(
        GetMutationEntityEventsUseCase,
        GetMutationEntityEventsArgs(mutation_id=mutation_id),
        as_user=as_user,
    )


async def test_a_mutation_shows_the_entities_it_changed(world: World) -> None:
    """With its name and who ran it."""
    await a_todo_renamed(world)
    update = (await mutations_of(world)).entries[0]

    events = await _events_of(world, update.mutation_id)

    assert events.mutation_name == "TodoTaskUpdateUseCase"
    assert {(e.entity_name, e.event_kind) for e in events.entries} == {
        ("TodoTask", "Updated"),
        ("InboxTask", "Updated"),
    }
    assert {e.user_ref_id for e in events.entries} == {world.user_ref_id}
    assert [u.ref_id for u in events.users] == [world.user_ref_id]
    timestamps = [e.timestamp for e in events.entries]
    assert timestamps == sorted(timestamps, reverse=True)


async def test_what_another_user_ran_is_not_shown(world: World) -> None:
    """Not even knowing its id: it carries what they changed."""
    bob = await another_user(world, "Bob")
    await a_todo_renamed(world, as_user=bob)
    bobs_update = (await mutations_of(world, as_user=bob)).entries[0]

    with pytest.raises(EntityNotFoundError):
        await _events_of(world, bobs_update.mutation_id)


async def test_a_mutation_that_never_ran_is_not_found(world: World) -> None:
    """There is nothing to show."""
    with pytest.raises(EntityNotFoundError):
        await _events_of(world, MutationId.new())
