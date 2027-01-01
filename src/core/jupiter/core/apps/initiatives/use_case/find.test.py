"""Tests for finding initiatives."""

from typing import Any

import pytest
from jupiter.core.apps.big_plans.testing.builders import a_big_plan, big_plan_link
from jupiter.core.apps.initiatives.status import InitiativeStatus
from jupiter.core.apps.initiatives.sub.measure.target.big_plan import (
    InitiativeBigPlanTarget,
)
from jupiter.core.apps.initiatives.testing.builders import (
    an_initiative,
    change_initiative,
    initiative_link,
)
from jupiter.core.apps.initiatives.testing.measures import a_measure
from jupiter.core.apps.initiatives.use_case.archive import (
    InitiativeArchiveArgs,
    InitiativeArchiveUseCase,
)
from jupiter.core.apps.initiatives.use_case.find import (
    InitiativeFindArgs,
    InitiativeFindResult,
    InitiativeFindUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_goal,
    an_aspect,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.use_case import UnavailableForContextError
from sqlalchemy import event
from sqlalchemy.engine import Engine


async def _find(
    world: World, *, as_user: EntityId | None = None, **options: Any
) -> InitiativeFindResult:
    fields: dict[str, Any] = {
        "allow_archived": None,
        "include_tags": None,
        "include_life_plan": None,
        "include_notes": None,
        "include_measures": None,
        "filter_ref_ids": None,
        "filter_statuses": None,
        "filter_aspect_ref_ids": None,
        "filter_chapter_ref_ids": None,
        "filter_goal_ref_ids": None,
        "filter_tag_ref_ids": None,
    }
    fields.update(options)
    return await world.execute(
        InitiativeFindUseCase, InitiativeFindArgs(**fields), as_user=as_user
    )


def _names(result: InitiativeFindResult) -> list[str]:
    return sorted(str(entry.initiative.name) for entry in result.entries)


async def test_nothing_is_found_when_there_is_nothing(world: World) -> None:
    """Nor what belongs to somebody else."""
    bob = await another_user(world)
    await an_initiative(world, "Bob's", as_user=bob)

    assert (await _find(world)).entries == []
    assert _names(await _find(world, as_user=bob)) == ["Bob's"]


async def test_plain_entries_carry_contacts_location_and_owner(world: World) -> None:
    """But none of what has to be asked for."""
    initiative = await an_initiative(world)
    await dress_up(world, initiative_link(initiative))

    (entry,) = (await _find(world)).entries

    assert entry.initiative == initiative
    assert [str(contact.name) for contact in entry.contacts] == ["Grace"]
    assert entry.location is not None
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status.user_ref_id == world.user_ref_id
    assert entry.tags == []
    assert entry.note is None
    assert (entry.aspect, entry.chapter, entry.goal) == (None, None, None)


async def test_entries_carry_what_is_asked_for(world: World) -> None:
    """Each with its own tags, note and life plan."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    dressed = await an_initiative(world, "Dressed")
    await dress_up(world, initiative_link(dressed))
    await an_initiative(
        world,
        "Placed",
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=chapter.ref_id,
        goal_ref_id=goal.ref_id,
    )

    result = await _find(
        world, include_tags=True, include_life_plan=True, include_notes=True
    )

    entries = {str(entry.initiative.name): entry for entry in result.entries}
    assert [str(tag.name) for tag in entries["Dressed"].tags] == ["home"]
    assert entries["Dressed"].note is not None
    assert entries["Dressed"].aspect is not None
    assert (entries["Dressed"].chapter, entries["Dressed"].goal) == (None, None)
    placed = entries["Placed"]
    assert (placed.tags, placed.contacts) == ([], [])
    assert (placed.note, placed.location) == (None, None)
    assert (placed.aspect, placed.chapter, placed.goal) == (aspect, chapter, goal)


async def test_initiatives_in_no_chapter_or_goal_have_just_an_aspect(
    world: World,
) -> None:
    """When none of those found is in one."""
    await an_initiative(world)

    (entry,) = (await _find(world, include_life_plan=True)).entries

    assert entry.aspect is not None
    assert (entry.chapter, entry.goal) == (None, None)


async def test_initiatives_are_filtered_as_asked(world: World) -> None:
    """Each filter takes any of its values, and together they narrow it down."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    plain = await an_initiative(world, "Plain")
    in_aspect: dict[str, Any] = {"aspect_ref_id": aspect.ref_id}
    await an_initiative(world, "Chapter", **in_aspect, chapter_ref_id=chapter.ref_id)
    with_goal = await an_initiative(world, "Goal", **in_aspect, goal_ref_id=goal.ref_id)
    await change_initiative(world, with_goal, status=InitiativeStatus.IN_PROGRESS)
    await change_initiative(world, plain, status=InitiativeStatus.FINISHED)

    async def found(**filters: Any) -> list[str]:
        return _names(await _find(world, **filters))

    assert await found(filter_ref_ids=[plain.ref_id]) == ["Plain"]
    assert await found(filter_aspect_ref_ids=[aspect.ref_id]) == ["Chapter", "Goal"]
    assert await found(filter_chapter_ref_ids=[chapter.ref_id]) == ["Chapter"]
    assert await found(filter_goal_ref_ids=[goal.ref_id]) == ["Goal"]
    assert await found(
        filter_statuses=[InitiativeStatus.IN_PROGRESS, InitiativeStatus.FINISHED]
    ) == ["Goal", "Plain"]
    assert (
        await found(
            filter_goal_ref_ids=[goal.ref_id],
            filter_statuses=[InitiativeStatus.FINISHED],
        )
        == []
    )


async def test_initiatives_are_filtered_by_tag(world: World) -> None:
    """The tags themselves come only when asked for."""
    tagged = await an_initiative(world, "Tagged")
    await an_initiative(world, "Plain")
    await dress_up(world, initiative_link(tagged))
    (tag,) = [
        tag
        for entry in (await _find(world, include_tags=True)).entries
        for tag in entry.tags
    ]

    (entry,) = (await _find(world, filter_tag_ref_ids=[tag.ref_id])).entries

    assert entry.initiative == tagged
    assert entry.tags == []
    assert _names(await _find(world, filter_tag_ref_ids=[EntityId("999")])) == []


async def test_archived_initiatives_are_found_only_when_asked(world: World) -> None:
    """Along with the rest."""
    await an_initiative(world, "Kept")
    gone = await an_initiative(world, "Gone")
    await world.execute(
        InitiativeArchiveUseCase, InitiativeArchiveArgs(ref_id=gone.ref_id)
    )

    assert _names(await _find(world)) == ["Kept"]
    assert _names(await _find(world, allow_archived=True)) == ["Gone", "Kept"]


@pytest.mark.parametrize(
    "filter_name",
    ["filter_aspect_ref_ids", "filter_chapter_ref_ids", "filter_goal_ref_ids"],
)
async def test_without_a_life_plan_there_is_none_to_filter_by(
    world: World, filter_name: str
) -> None:
    """Asking to is refused."""
    await world.set_workspace_feature(WorkspaceFeature.LIFE_PLAN, False)

    no_values: dict[str, Any] = {filter_name: []}
    with pytest.raises(UnavailableForContextError):
        await _find(world, **no_values)


async def test_measures_come_only_when_asked(world: World) -> None:
    """Each with its own initiative, and none for one that has none."""
    health, home = await an_initiative(world), await an_initiative(world, "A home")
    big_plan = await a_big_plan(world)
    measure = await a_measure(
        world, home, big_plan_link(big_plan), InitiativeBigPlanTarget.new(None)
    )

    plain = await _find(world)
    full = await _find(world, include_measures=True)

    assert [entry.measures for entry in plain.entries] == [None, None]
    measures = {entry.initiative.ref_id: entry.measures for entry in full.entries}
    assert measures[health.ref_id] == []
    (entry,) = measures[home.ref_id] or []
    assert (entry.measure, entry.big_plan) == (measure, big_plan)
    assert entry.progress is not None
    assert (await _find(world, include_measures=True, filter_ref_ids=[])).entries == []


async def test_more_measures_are_not_more_queries(world: World) -> None:
    """A page of many initiatives is as quick to find."""
    queries: list[str] = []

    async def count() -> int:
        queries.clear()
        await _find(world, include_measures=True)
        return len(queries)

    async def one_more(name: str) -> None:
        initiative, big_plan = (
            await an_initiative(world, name),
            await a_big_plan(world, name),
        )
        await a_measure(
            world,
            initiative,
            big_plan_link(big_plan),
            InitiativeBigPlanTarget.new(None),
        )

    @event.listens_for(Engine, "before_cursor_execute")
    def _listen(*args: Any) -> None:
        queries.append(args[2])

    try:
        await one_more("One")
        with_one = await count()
        for name in ("Two", "Three", "Four"):
            await one_more(name)
        assert await count() == with_one > 0
    finally:
        event.remove(Engine, "before_cursor_execute", _listen)
