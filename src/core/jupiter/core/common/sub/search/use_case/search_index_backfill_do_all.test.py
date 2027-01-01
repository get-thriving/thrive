"""Tests for bringing the search index in line with what is stored."""

import dataclasses
from typing import Any

import pytest
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.big_plans.testing.builders import (
    a_milestone as a_big_plan_milestone,
)
from jupiter.core.apps.chores.name import ChoreName
from jupiter.core.apps.chores.testing.builders import chore_create_args
from jupiter.core.apps.chores.use_case.create import ChoreCreateUseCase
from jupiter.core.apps.chores.use_case.update import ChoreUpdateArgs, ChoreUpdateUseCase
from jupiter.core.apps.initiatives.testing.builders import an_initiative
from jupiter.core.apps.life_plan.testing.builders import a_milestone, an_aspect
from jupiter.core.apps.metrics.testing.builders import a_metric, an_entry
from jupiter.core.apps.prm.testing.builders import a_person, an_occasion
from jupiter.core.apps.smart_lists.testing.builders import (
    a_smart_list,
    a_smart_list_item,
)
from jupiter.core.apps.time_plans.testing.builders import a_time_plan, plan_inbox_tasks
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.apps.working_mem.collection import WorkingMemCollection
from jupiter.core.apps.working_mem.root import WorkingMem
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.search.entity_indexing_record import (
    SearchEntityIndexingRecord,
)
from jupiter.core.common.sub.search.service.entity_index import INDEX_METHOD_VERSION
from jupiter.core.common.sub.search.testing.builders import (
    a_chore_named,
    an_indexing_record,
    names_in,
    search_domain_ref_id,
    search_for,
)
from jupiter.core.common.sub.search.use_case import search_index_backfill_do_all
from jupiter.core.common.sub.search.use_case.search_index_backfill_do_all import (
    SearchIndexBackfillDoAllArgs,
    SearchIndexBackfillDoAllUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def _no_change(ref_id: EntityId) -> ChoreUpdateArgs:
    nothing: UpdateAction[Any] = UpdateAction.do_nothing()
    return ChoreUpdateArgs(
        ref_id=ref_id,
        name=nothing,
        aspect_ref_id=nothing,
        chapter_ref_id=nothing,
        goal_ref_id=nothing,
        stack_ref_id=nothing,
        is_key=nothing,
        eisen=nothing,
        difficulty=nothing,
        actionable_from_day=nothing,
        actionable_from_month=nothing,
        due_at_day=nothing,
        due_at_month=nothing,
        must_do=nothing,
        skip_rule=nothing,
        start_at_date=nothing,
        end_at_date=nothing,
        schedulability=nothing,
        scheduling_event_duration_mins=nothing,
        scheduling_event_count=nothing,
        suspended=nothing,
    )


async def _backfill(world: World) -> None:
    await world.execute(SearchIndexBackfillDoAllUseCase, SearchIndexBackfillDoAllArgs())


async def _record(
    world: World, entity_type: str, ref_id: EntityId
) -> SearchEntityIndexingRecord | None:
    domain_ref_id = await search_domain_ref_id(world)
    async with world.ports.search_indexing_storage_engine.get_unit_of_work() as uow:
        return await uow.search_entity_indexing_record_repository.load_optional(
            domain_ref_id, entity_type, ref_id
        )


async def test_what_is_not_indexed_is_indexed(world: World) -> None:
    """Of every kind, children of other entities included."""
    chore = await a_chore_named(world, "Books")
    await an_initiative(world, "Read the famous plays")
    smart_list = await a_smart_list(world, "Movies")
    await a_smart_list_item(world, smart_list.ref_id, "Dune")

    await _backfill(world)

    assert names_in(await search_for(world, "Books")) == ["Books"]
    assert names_in(await search_for(world, "plays")) == ["Read the famous plays"]
    assert names_in(await search_for(world, "Movies")) == ["Movies"]
    assert names_in(await search_for(world, "Dune")) == ["Dune"]
    record = await _record(world, "Chore", chore.ref_id)
    assert record is not None
    assert record.index_method_version == INDEX_METHOD_VERSION


async def test_what_is_indexed_when_saved_is_kept(world: World) -> None:
    """Occasions and the milestones of a life plan included."""
    person = await a_person(world, "Ada")
    occasion = await an_occasion(world, person, "Graduation day")
    milestone = await a_milestone(world, await an_aspect(world), "First marathon")

    await _backfill(world)

    assert await _record(world, "Occasion", occasion.ref_id) is not None
    assert await _record(world, "Milestone", milestone.ref_id) is not None
    assert names_in(await search_for(world, "Graduation")) == ["Graduation day"]
    assert names_in(await search_for(world, "marathon")) == ["First marathon"]


async def test_what_is_read_through_its_parent_is_indexed(world: World) -> None:
    """A big plan's milestones, and the working memory, for who reads those."""
    big_plan = await a_big_plan(world, "Move house")
    big_plan_milestone = await a_big_plan_milestone(
        world, big_plan.ref_id, name="Boxes packed"
    )
    grace_ref_id, _ = await world.sign_up(
        EmailAddress("grace@example.com"), name="Grace"
    )

    await _backfill(world)

    assert await _record(world, "BigPlanMilestone", big_plan_milestone.ref_id)
    assert names_in(await search_for(world, "Boxes")) == ["Boxes packed"]
    assert names_in(await search_for(world, "Boxes", user_ref_id=grace_ref_id)) == []
    async with world.uow() as uow:
        collection = await uow.get_for(WorkingMemCollection).load_by_parent(
            world.workspace_ref_id
        )
        working_mems = await uow.get_for(WorkingMem).find_summary(
            collection.ref_id, allow_archived=True
        )
    [working_mem] = working_mems
    assert await _record(world, "WorkingMem", working_mem.ref_id)


async def test_what_is_read_through_its_plan_or_metric_is_indexed(
    world: World,
) -> None:
    """The activities of each time plan, and the entries of each metric."""
    plan = await a_time_plan(world)
    todo = await a_todo(world)
    (activity,) = await plan_inbox_tasks(world, plan, todo.new_inbox_task.ref_id)
    metric = await a_metric(world)
    entry = await an_entry(world, metric.ref_id)

    await _backfill(world)

    assert await _record(world, "TimePlanActivity", activity.ref_id)
    assert await _record(world, "MetricEntry", entry.ref_id)


async def test_what_is_indexed_and_unchanged_is_left_alone(world: World) -> None:
    """It is not indexed again."""
    chore = await a_chore_named(world, "Books")
    await _backfill(world)
    indexed_at = world.time.get_current_time()
    world.time.advance(minutes=5)

    await _backfill(world)

    record = await _record(world, "Chore", chore.ref_id)
    assert record is not None
    assert record.last_modified_time == indexed_at


async def test_what_changed_since_it_was_indexed_is_indexed_again(
    world: World,
) -> None:
    """As it is now."""
    chore = await a_chore_named(world, "Books")
    await _backfill(world)
    world.time.advance(minutes=5)
    await world.execute(
        ChoreUpdateUseCase,
        dataclasses.replace(
            _no_change(chore.ref_id), name=UpdateAction.change_to(ChoreName("Movies"))
        ),
    )

    await _backfill(world)

    assert names_in(await search_for(world, "Books")) == []
    assert names_in(await search_for(world, "Movies")) == ["Movies"]


async def test_what_was_indexed_the_old_way_is_indexed_again(world: World) -> None:
    """With the way of now."""
    chore = await a_chore_named(world, "Books")
    await _backfill(world)
    record = await _record(world, "Chore", chore.ref_id)
    assert record is not None
    async with world.ports.search_indexing_storage_engine.get_unit_of_work() as uow:
        await uow.search_entity_indexing_record_repository.upsert(
            dataclasses.replace(record, index_method_version=INDEX_METHOD_VERSION - 1)
        )

    await _backfill(world)

    again = await _record(world, "Chore", chore.ref_id)
    assert again is not None
    assert again.index_method_version == INDEX_METHOD_VERSION


async def test_what_is_indexed_but_gone_is_taken_out(world: World) -> None:
    """With the record of where it was."""
    domain_ref_id = await search_domain_ref_id(world)
    async with world.ports.search_indexing_storage_engine.get_unit_of_work() as uow:
        await uow.search_entity_indexing_record_repository.upsert(
            an_indexing_record(domain_ref_id, "999", "Chore", object_id="Chore:999")
        )

    await _backfill(world)

    assert await _record(world, "Chore", EntityId("999")) is None


async def test_a_workspace_that_fails_is_skipped_and_the_others_go_on(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Its error is logged, and the next workspace is still indexed."""
    bob, bobs = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    await a_chore_named(world, "Books")
    await world.execute(
        ChoreCreateUseCase, chore_create_args(name=ChoreName("Comics")), as_user=bob
    )
    load = search_index_backfill_do_all._load_workspace_summaries_for_entity_tag

    async def load_or_fail(uow: Any, workspace: Any, tag: Any) -> Any:
        if workspace.ref_id == world.workspace_ref_id:
            raise RuntimeError("Bad data")
        return await load(uow, workspace, tag)

    monkeypatch.setattr(
        search_index_backfill_do_all,
        "_load_workspace_summaries_for_entity_tag",
        load_or_fail,
    )

    await _backfill(world)

    assert names_in(await search_for(world, "Books")) == []
    found = await search_for(world, "Comics", user_ref_id=bob, workspace_ref_id=bobs)
    assert names_in(found) == ["Comics"]
