"""Tests for building the note of a time plan."""

import dataclasses

from jupiter.core.apps.life_plan.testing.builders import a_goal, an_aspect
from jupiter.core.apps.time_plans.domain import TimePlanDomain
from jupiter.core.apps.time_plans.root import TimePlan
from jupiter.core.apps.time_plans.service.build_note import BuildNoteService
from jupiter.core.apps.time_plans.sub.question.root import TimePlanQuestion
from jupiter.core.apps.time_plans.testing.builders import a_question, time_plan_link
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.notes.collection import NoteCollection
from jupiter.core.common.sub.notes.content_block import HeadingBlock, ParagraphBlock
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.testing.world import World
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import DomainUnitOfWork


async def _build(
    world: World,
    period: RecurringTaskPeriod = RecurringTaskPeriod.WEEKLY,
    *,
    order: list[TimePlanQuestion] | None = None,
    filter_questions: list[TimePlanQuestion] | None = None,
    include_aspects: bool | None = None,
    include_goals: bool | None = None,
    collection_includes_aspects: bool = False,
    collection_includes_goals: bool = False,
) -> Note:
    async with world.uow() as uow:
        return await _build_in(
            world,
            uow,
            period,
            order=order,
            filter_questions=filter_questions,
            include_aspects=include_aspects,
            include_goals=include_goals,
            collection_includes_aspects=collection_includes_aspects,
            collection_includes_goals=collection_includes_goals,
        )


async def _build_in(
    world: World,
    uow: DomainUnitOfWork,
    period: RecurringTaskPeriod,
    *,
    order: list[TimePlanQuestion] | None,
    filter_questions: list[TimePlanQuestion] | None,
    include_aspects: bool | None,
    include_goals: bool | None,
    collection_includes_aspects: bool,
    collection_includes_goals: bool,
) -> Note:
    ctx = world.domain_context()
    workspace = await uow.get_for(Workspace).load_by_id(world.workspace_ref_id)
    collection = await uow.get_for(TimePlanDomain).load_by_parent(
        world.workspace_ref_id
    )
    collection = dataclasses.replace(
        collection,
        include_aspects_in_note=collection_includes_aspects,
        include_goals_in_note=collection_includes_goals,
    )
    if order is not None:
        collection = collection.reorder_questions(
            ctx, period, [question.ref_id for question in order]
        )
    note_collection = await uow.get_for(NoteCollection).load_by_parent(
        world.workspace_ref_id
    )
    time_plan = TimePlan.new_time_plan_for_user(
        ctx,
        time_plan_domain_ref_id=collection.ref_id,
        right_now=ADate.from_str("2026-06-15"),
        period=period,
    ).assign_ref_id(EntityId("1"))
    return await BuildNoteService().do_it(
        ctx,
        uow,
        workspace=workspace,
        time_plan_domain=collection,
        note_collection_ref_id=note_collection.ref_id,
        time_plan=time_plan,
        filter_question_ref_ids=(
            [question.ref_id for question in filter_questions]
            if filter_questions is not None
            else None
        ),
        include_aspects=include_aspects,
        include_goals=include_goals,
    )


def _headings(note: Note) -> list[str]:
    return [block.text for block in note.content if isinstance(block, HeadingBlock)]


async def test_each_question_of_the_period_is_a_section_to_write_in(
    world: World,
) -> None:
    """A heading and an empty paragraph, for the questions of that period only."""
    await a_question(world, "What went well?")
    await a_question(world, "What did I learn?")
    await a_question(world, "How was the month?", RecurringTaskPeriod.MONTHLY)

    note = await _build(world)

    assert note.owner == time_plan_link(
        TimePlan.new_time_plan_for_user(
            world.domain_context(),
            time_plan_domain_ref_id=EntityId("1"),
            right_now=ADate.from_str("2026-06-15"),
            period=RecurringTaskPeriod.WEEKLY,
        ).assign_ref_id(EntityId("1"))
    )
    assert _headings(note) == ["What went well?", "What did I learn?"]
    assert [type(block) for block in note.content] == [
        HeadingBlock,
        ParagraphBlock,
        HeadingBlock,
        ParagraphBlock,
    ]
    assert all(
        block.text == "" for block in note.content if isinstance(block, ParagraphBlock)
    )


async def test_the_questions_follow_their_order_and_the_rest_come_after(
    world: World,
) -> None:
    """In the order they were made, whatever order the database gives them in."""
    first = await a_question(world, "First")
    second = await a_question(world, "Second")
    third = await a_question(world, "Third")

    note = await _build(world, order=[third, first, third])

    assert _headings(note) == ["Third", "First", "Second"]
    assert second.ref_id not in (first.ref_id, third.ref_id)


async def test_only_the_questions_asked_for_are_used(world: World) -> None:
    """And none at all when an empty list is asked for."""
    first = await a_question(world, "First")
    await a_question(world, "Second")

    assert _headings(await _build(world, filter_questions=[first])) == ["First"]
    assert _headings(await _build(world, filter_questions=[])) == []


async def test_an_archived_question_is_left_out(world: World) -> None:
    """It is no longer asked."""
    question = await a_question(world, "Old")
    async with world.uow() as uow:
        await uow.get_for(TimePlanQuestion).save(
            question.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    assert _headings(await _build(world)) == []


async def test_a_monthly_note_has_a_section_per_aspect_but_no_goals(
    world: World,
) -> None:
    """Goals are only for quarterly and longer notes."""
    health = await an_aspect(world, "Health")
    await an_aspect(world, "Sleep", parent=health)
    await a_goal(world, health, "Run a marathon")

    note = await _build(
        world, RecurringTaskPeriod.MONTHLY, include_aspects=True, include_goals=True
    )

    assert _headings(note) == ["⭐ Health", "⭐ Health / Sleep"]


async def test_a_quarterly_note_has_the_aspects_and_goals_with_their_paths(
    world: World,
) -> None:
    """A goal shows its aspect and the goals above it."""
    health = await an_aspect(world, "Health")
    marathon = await a_goal(world, health, "Run a marathon")
    await a_goal(world, health, "Run 10k", parent=marathon)

    note = await _build(
        world, RecurringTaskPeriod.QUARTERLY, include_aspects=True, include_goals=True
    )

    assert _headings(note) == [
        "⭐ Health",
        "🎯 Health / Run a marathon",
        "🎯 Health / Run a marathon / Run 10k",
    ]

    only_goals = await _build(
        world, RecurringTaskPeriod.QUARTERLY, include_aspects=False, include_goals=True
    )
    assert _headings(only_goals) == [
        "🎯 Health / Run a marathon",
        "🎯 Health / Run a marathon / Run 10k",
    ]


async def test_the_settings_say_what_goes_in_when_the_time_plan_does_not(
    world: World,
) -> None:
    """The time plan's choice wins when it makes one."""
    await an_aspect(world, "Health")

    from_settings = await _build(
        world, RecurringTaskPeriod.YEARLY, collection_includes_aspects=True
    )
    overridden = await _build(
        world,
        RecurringTaskPeriod.YEARLY,
        include_aspects=False,
        collection_includes_aspects=True,
    )
    weekly = await _build(world, include_aspects=True, include_goals=True)

    assert _headings(from_settings) == ["⭐ Health"]
    assert _headings(overridden) == []
    assert _headings(weekly) == []
