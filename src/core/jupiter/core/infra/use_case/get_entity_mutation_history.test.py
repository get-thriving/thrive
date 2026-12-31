"""Tests for the history of the mutations of an entity."""

import pytest
from jupiter.core.apps.big_plans.testing.builders import a_big_plan, a_milestone
from jupiter.core.apps.todo.testing.builders import todo_link
from jupiter.core.apps.working_mem.testing.builders import the_working_mem
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
    workspace_of,
)
from jupiter.core.infra.testing.builders import a_todo_renamed
from jupiter.core.infra.use_case.get_entity_mutation_history import (
    GetEntityMutationHistoryArgs,
    GetEntityMutationHistoryResult,
    GetEntityMutationHistoryUseCase,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _history_of(
    world: World,
    entity_type: NamedEntityTag,
    ref_id: EntityId,
    as_user: EntityId | None = None,
) -> GetEntityMutationHistoryResult:
    return await world.execute(
        GetEntityMutationHistoryUseCase,
        GetEntityMutationHistoryArgs(entity_type=entity_type, entity_ref_id=ref_id),
        as_user=as_user,
    )


async def test_an_entity_shows_what_was_done_to_it(world: World) -> None:
    """Newest first, with the mutations that did it and their users."""
    todo = await a_todo_renamed(world)

    history = await _history_of(world, NamedEntityTag.TODO_TASK, todo.ref_id)

    of_the_todo = [
        (e.mutation_name, e.event_name)
        for e in history.entries
        if e.entity_name == "TodoTask"
    ]
    assert of_the_todo[0][0] == "TodoTaskUpdateUseCase"
    assert of_the_todo[-1][0] == "TodoTaskCreateUseCase"
    timestamps = [e.timestamp for e in history.entries]
    assert timestamps == sorted(timestamps, reverse=True)
    assert {e.user_ref_id for e in history.entries} == {world.user_ref_id}
    assert [u.ref_id for u in history.users] == [world.user_ref_id]


async def test_what_hangs_off_an_entity_is_in_its_history(world: World) -> None:
    """Such as the inbox task of a todo."""
    todo = await a_todo_renamed(world)

    history = await _history_of(world, NamedEntityTag.TODO_TASK, todo.ref_id)

    assert "InboxTask" in {e.entity_name for e in history.entries}


async def test_an_entity_shared_with_a_user_shows_its_history(world: World) -> None:
    """And not before."""
    todo = await a_todo_renamed(world)
    bob = await another_user(world, "Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _history_of(world, NamedEntityTag.TODO_TASK, todo.ref_id, as_user=bob)
    await invite(world, todo_link(todo), bob)
    after = await _history_of(world, NamedEntityTag.TODO_TASK, todo.ref_id, as_user=bob)

    assert len(after.entries) >= 2


async def test_a_user_sees_the_history_of_their_working_mem(world: World) -> None:
    """But not of another's, which is shared with no one."""
    adas = await the_working_mem(world)
    bob = await another_user(world, "Bob")
    assert await workspace_of(world, bob) != world.workspace_ref_id

    mine = await _history_of(world, NamedEntityTag.WORKING_MEM, adas.ref_id)
    bobs = await _history_of(
        world, NamedEntityTag.WORKING_MEM, adas.ref_id, as_user=bob
    )

    assert [e.event_name for e in mine.entries] != []
    assert bobs.entries == []


async def test_a_kind_that_is_not_an_entity_has_no_history(world: World) -> None:
    """There is nothing to check access against."""
    todo = await a_todo_renamed(world)

    history = await _history_of(world, NamedEntityTag.OTHER, todo.ref_id)

    assert history.entries == []


async def test_an_entity_that_is_not_there_has_no_history(world: World) -> None:
    """Nothing is told of it."""
    history = await _history_of(world, NamedEntityTag.TODO_TASK, EntityId("999"))

    assert (history.entries, history.users) == ([], [])


async def test_a_milestone_shows_its_history_to_who_sees_its_big_plan(
    world: World,
) -> None:
    """It has no access of its own."""
    big_plan = await a_big_plan(world)
    milestone = await a_milestone(world, big_plan.ref_id)
    bob = await another_user(world, "Bob")

    mine = await _history_of(world, NamedEntityTag.BIG_PLAN_MILESTONE, milestone.ref_id)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _history_of(
            world, NamedEntityTag.BIG_PLAN_MILESTONE, milestone.ref_id, as_user=bob
        )
    missing = await _history_of(
        world, NamedEntityTag.BIG_PLAN_MILESTONE, EntityId("999")
    )

    assert "BigPlanMilestoneCreateUseCase" in {e.mutation_name for e in mine.entries}
    assert missing.entries == []
