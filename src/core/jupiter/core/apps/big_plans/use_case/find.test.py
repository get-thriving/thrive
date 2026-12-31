"""Tests for finding big plans."""

from typing import Any

import pytest
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.big_plans.testing.builders import (
    a_big_plan,
    a_dressed_up_big_plan,
    big_plan_link,
    put_in_status,
)
from jupiter.core.apps.big_plans.use_case.archive import (
    BigPlanArchiveArgs,
    BigPlanArchiveUseCase,
)
from jupiter.core.apps.big_plans.use_case.find import (
    BigPlanFindArgs,
    BigPlanFindResult,
    BigPlanFindUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_goal,
    an_aspect,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_big_plan_task
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.use_case import UnavailableForContextError


async def _find(
    world: World, *, as_user: EntityId | None = None, **options: Any
) -> BigPlanFindResult:
    fields: dict[str, Any] = {
        "allow_archived": None,
        "include_tags": None,
        "include_life_plan": None,
        "include_inbox_tasks": None,
        "include_notes": None,
        "include_milestones": None,
        "include_stats": None,
        "filter_just_workable": None,
        "filter_ref_ids": None,
        "filter_aspect_ref_ids": None,
    }
    fields.update(options)
    return await world.execute(
        BigPlanFindUseCase, BigPlanFindArgs(**fields), as_user=as_user
    )


def _names(result: BigPlanFindResult) -> list[str]:
    return sorted(str(entry.big_plan.name) for entry in result.entries)


async def test_nothing_is_found_when_there_is_nothing(world: World) -> None:
    """No entries."""
    assert (await _find(world)).entries == []


async def test_plain_entries_carry_contacts_location_and_owner(world: World) -> None:
    """But none of what has to be asked for."""
    big_plan, _ = await a_dressed_up_big_plan(world)

    (entry,) = (await _find(world)).entries

    assert entry.big_plan == big_plan
    assert [str(contact.name) for contact in entry.contacts] == ["Grace"]
    assert entry.location is not None
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status is not None
    assert entry.tags == []
    assert entry.note is None
    assert (entry.milestones, entry.stats, entry.inbox_tasks) == (None, None, None)
    assert (entry.aspect, entry.chapter, entry.goal) == (None, None, None)


async def test_entries_carry_what_is_asked_for(world: World) -> None:
    """Each with its own tags, note, milestones, stats, tasks and life plan."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    big_plan, milestone = await a_dressed_up_big_plan(world)
    other = await a_big_plan(
        world,
        "Run",
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=chapter.ref_id,
        goal_ref_id=goal.ref_id,
    )
    task = await a_big_plan_task(world, big_plan)

    result = await _find(
        world,
        include_tags=True,
        include_life_plan=True,
        include_inbox_tasks=True,
        include_notes=True,
        include_milestones=True,
        include_stats=True,
    )

    entries = {entry.big_plan.ref_id: entry for entry in result.entries}
    dressed, plain = entries[big_plan.ref_id], entries[other.ref_id]
    assert [str(tag.name) for tag in dressed.tags] == ["home"]
    assert dressed.note is not None
    assert dressed.milestones == [milestone]
    assert dressed.stats is not None
    assert dressed.stats.all_inbox_tasks_cnt == 1
    assert [it.ref_id for it in dressed.inbox_tasks or []] == [task.ref_id]
    assert dressed.aspect is not None
    assert (dressed.chapter, dressed.goal) == (None, None)
    assert (plain.tags, plain.note, plain.milestones, plain.inbox_tasks) == (
        [],
        None,
        [],
        [],
    )
    assert (plain.aspect, plain.chapter, plain.goal) == (aspect, chapter, goal)


async def test_big_plans_are_filtered_as_asked(world: World) -> None:
    """By id, by aspect, and to the workable ones."""
    aspect = await an_aspect(world)
    move = await a_big_plan(world, "Move house")
    await a_big_plan(world, "Run", aspect_ref_id=aspect.ref_id)
    await put_in_status(world, await a_big_plan(world, "Sell car"), BigPlanStatus.DONE)

    assert _names(await _find(world, filter_ref_ids=[move.ref_id])) == ["Move house"]
    assert _names(await _find(world, filter_aspect_ref_ids=[aspect.ref_id])) == ["Run"]
    assert _names(await _find(world, filter_just_workable=True)) == [
        "Move house",
        "Run",
    ]


async def test_archived_big_plans_are_found_only_when_asked(world: World) -> None:
    """Along with the rest."""
    await a_big_plan(world, "Kept")
    gone = await a_big_plan(world, "Gone")
    await world.execute(BigPlanArchiveUseCase, BigPlanArchiveArgs(ref_id=gone.ref_id))

    assert _names(await _find(world)) == ["Kept"]
    assert _names(await _find(world, allow_archived=True)) == ["Gone", "Kept"]


async def test_shared_big_plans_are_found_with_their_owner(world: World) -> None:
    """By those they are shared with."""
    bob = await another_user(world)
    big_plan = await a_big_plan(world)
    await a_big_plan(world, "Private")
    await invite(world, big_plan_link(big_plan), bob, level=AccessLevel.READER)

    (entry,) = (await _find(world, as_user=bob)).entries

    assert entry.big_plan.ref_id == big_plan.ref_id
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status.user_ref_id == bob


async def test_without_a_life_plan_there_are_no_aspects_to_filter_by(
    world: World,
) -> None:
    """Asking to is refused."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    with pytest.raises(UnavailableForContextError):
        await _find(world, filter_aspect_ref_ids=[])
