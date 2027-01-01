"""What the fast info repository does, on each backend. See ADR 0027."""

from jupiter.core.application.fast_info_repository import FastInfoRepository
from jupiter.core.apps.big_plans.collection import BigPlanCollection
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.chores.collection import ChoreCollection
from jupiter.core.apps.chores.testing.builders import a_chore
from jupiter.core.apps.habits.collection import HabitCollection
from jupiter.core.apps.habits.sub.habit.use_case.archive import (
    HabitArchiveArgs,
    HabitArchiveUseCase,
)
from jupiter.core.apps.habits.testing.builders import a_habit
from jupiter.core.apps.initiatives.collection import InitiativeCollection
from jupiter.core.apps.initiatives.testing.builders import an_initiative
from jupiter.core.apps.journals.collection import JournalCollection
from jupiter.core.apps.journals.testing.builders import a_journal
from jupiter.core.apps.life_plan.root import LifePlan
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_goal,
    an_aspect,
    the_root_aspect,
)
from jupiter.core.apps.metrics.collection import MetricCollection
from jupiter.core.apps.metrics.testing.builders import a_metric
from jupiter.core.apps.prm.root import PRM
from jupiter.core.apps.prm.testing.builders import a_person
from jupiter.core.apps.schedule.domain import ScheduleDomain
from jupiter.core.apps.smart_lists.collection import SmartListCollection
from jupiter.core.apps.smart_lists.testing.builders import a_smart_list
from jupiter.core.apps.todo.domain import TodoDomain
from jupiter.core.apps.todo.testing.builders import a_todo
from jupiter.core.apps.vacations.collection import VacationCollection
from jupiter.core.apps.vacations.testing.builders import a_vacation
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.sub.request.root import AccessRequest
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
    link_to,
    request_access,
)
from jupiter.core.common.sub.access.use_case.acknowledge_access_invite import (
    AcknowledgeAccessInviteArgs,
    AcknowledgeAccessInviteUseCase,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId

_HABITS = [NamedEntityTag.HABIT.value]


async def repository_is(world: World, fast_info: type) -> None:
    """The storage hands out the repository of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get(FastInfoRepository), fast_info)


async def _habit_collection(world: World) -> EntityId:
    async with world.uow() as uow:
        collection = await uow.get_for(HabitCollection).load_by_parent(
            world.workspace_ref_id
        )
    return collection.ref_id


async def summaries_are_of_what_the_user_can_see(world: World) -> None:
    """Another user sees an entity once it is shared with them."""
    habit = await a_habit(world, "Read")
    bob = await another_user(world, "Bob")
    collection = await _habit_collection(world)

    async with world.uow() as uow:
        fast_info = uow.get(FastInfoRepository)
        [mine] = await fast_info.find_all_habit_summaries(
            collection, world.user_ref_id, allow_archived=False
        )
        assert (
            await fast_info.find_all_habit_summaries(
                collection, bob, allow_archived=False
            )
            == []
        )
    await invite(world, link_to(habit), bob)
    async with world.uow() as uow:
        [shared] = await uow.get(FastInfoRepository).find_all_habit_summaries(
            collection, bob, allow_archived=False
        )

    assert mine.ref_id == shared.ref_id == habit.ref_id
    assert str(mine.name) == "Read"
    assert mine.period == RecurringTaskPeriod.WEEKLY
    assert mine.is_key is False
    assert mine.aspect_ref_id == habit.aspect_ref_id


async def archived_entities_come_only_when_asked_for(world: World) -> None:
    """For every kind alike."""
    habit = await a_habit(world)
    await world.execute(HabitArchiveUseCase, HabitArchiveArgs(ref_id=habit.ref_id))
    collection = await _habit_collection(world)

    async with world.uow() as uow:
        fast_info = uow.get(FastInfoRepository)
        live = await fast_info.find_all_habit_summaries(
            collection, world.user_ref_id, allow_archived=False
        )
        everything = await fast_info.find_all_habit_summaries(
            collection, world.user_ref_id, allow_archived=True
        )

    assert live == []
    assert [h.ref_id for h in everything] == [habit.ref_id]


async def every_kind_is_summarized(world: World, allow_archived: bool) -> None:
    """From its own collection, with what the app needs of it."""
    root = await the_root_aspect(world)
    aspect = await an_aspect(world, "Health")
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    vacation = (await a_vacation(world)).new_vacation
    todo = (await a_todo(world)).new_todo_task
    chore = await a_chore(world)
    big_plan = await a_big_plan(world)
    initiative = await an_initiative(world, is_key=True)
    placed_initiative = await an_initiative(
        world,
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=chapter.ref_id,
        goal_ref_id=goal.ref_id,
    )
    smart_list = await a_smart_list(world)
    metric = await a_metric(world)
    person = await a_person(world)
    ws = world.workspace_ref_id
    me = world.user_ref_id

    async with world.uow() as uow:
        life_plan = await uow.get_for(LifePlan).load_by_parent(ws)
        f = uow.get(FastInfoRepository)
        vacations = await f.find_all_vacation_summaries(
            (await uow.get_for(VacationCollection).load_by_parent(ws)).ref_id,
            me,
            allow_archived,
        )
        streams = await f.find_all_schedule_stream_summaries(
            (await uow.get_for(ScheduleDomain).load_by_parent(ws)).ref_id,
            me,
            allow_archived,
        )
        aspects = await f.find_all_aspect_summaries(
            life_plan.ref_id, me, allow_archived
        )
        chapters = await f.find_all_chapter_summaries(
            life_plan.ref_id, me, allow_archived
        )
        milestones = await f.find_all_milestone_summaries(
            life_plan.ref_id, me, allow_archived
        )
        goals = await f.find_all_goal_summaries(life_plan.ref_id, me, allow_archived)
        todos = await f.find_all_todo_task_summaries(
            (await uow.get_for(TodoDomain).load_by_parent(ws)).ref_id,
            me,
            allow_archived,
        )
        chores = await f.find_all_chore_summaries(
            (await uow.get_for(ChoreCollection).load_by_parent(ws)).ref_id,
            me,
            allow_archived,
        )
        big_plans = await f.find_all_big_plan_summaries(
            (await uow.get_for(BigPlanCollection).load_by_parent(ws)).ref_id,
            me,
            allow_archived,
        )
        initiatives = await f.find_all_initiative_summaries(
            (await uow.get_for(InitiativeCollection).load_by_parent(ws)).ref_id,
            me,
            allow_archived,
        )
        smart_lists = await f.find_all_smart_list_summaries(
            (await uow.get_for(SmartListCollection).load_by_parent(ws)).ref_id,
            me,
            allow_archived,
        )
        metrics = await f.find_all_metric_summaries(
            (await uow.get_for(MetricCollection).load_by_parent(ws)).ref_id,
            me,
            allow_archived,
        )
        persons = await f.find_all_person_summaries(
            (await uow.get_for(PRM).load_by_parent(ws)).ref_id, me, allow_archived
        )

    assert [v.ref_id for v in vacations] == [vacation.ref_id]
    assert [str(s.name) for s in streams] == ["Work"]
    assert {(a.ref_id, a.parent_aspect_ref_id) for a in aspects} == {
        (root.ref_id, None),
        (aspect.ref_id, root.ref_id),
    }
    assert [(c.ref_id, c.aspect_ref_id) for c in chapters] == [
        (chapter.ref_id, aspect.ref_id)
    ]
    assert [str(m.name) for m in milestones] == ["Birth"]
    assert [(g.ref_id, g.aspect_ref_id) for g in goals] == [
        (goal.ref_id, aspect.ref_id)
    ]
    assert [(t.ref_id, t.chapter_ref_id, t.goal_ref_id) for t in todos] == [
        (todo.ref_id, None, None)
    ]
    assert [c.ref_id for c in chores] == [chore.ref_id]
    assert [(b.ref_id, b.is_key) for b in big_plans] == [(big_plan.ref_id, False)]
    assert {
        (i.ref_id, i.aspect_ref_id, i.chapter_ref_id, i.goal_ref_id, i.is_key)
        for i in initiatives
    } == {
        (initiative.ref_id, root.ref_id, None, None, True),
        (
            placed_initiative.ref_id,
            aspect.ref_id,
            chapter.ref_id,
            goal.ref_id,
            False,
        ),
    }
    assert [s.ref_id for s in smart_lists] == [smart_list.ref_id]
    assert [(m.ref_id, m.is_key) for m in metrics] == [(metric.ref_id, False)]
    assert [p.ref_id for p in persons] == [person.ref_id]


async def journals_are_found_in_a_date_range(
    world: World, allow_archived: bool
) -> None:
    """Of the days they are for, both ends included."""
    week = await a_journal(world, "2026-06-15")
    await a_journal(world, "2026-03-02")
    async with world.uow() as uow:
        collection = await uow.get_for(JournalCollection).load_by_parent(
            world.workspace_ref_id
        )
        found = await uow.get(FastInfoRepository).find_all_journal_summaries(
            collection.ref_id,
            world.user_ref_id,
            allow_archived=allow_archived,
            filter_start_date=ADate.from_str("2026-06-01"),
            filter_end_date=ADate.from_str("2026-06-15"),
        )

    assert [j.ref_id for j in found] == [week.ref_id]


async def invites_are_for_the_one_invited(world: World) -> None:
    """Of the kinds asked for, until they acknowledge them."""
    habit = await a_habit(world)
    bob = await another_user(world, "Bob")
    await invite(world, link_to(habit), bob)

    async with world.uow() as uow:
        f = uow.get(FastInfoRepository)
        [bobs] = await f.find_all_access_invites_for_user(bob, _HABITS)
        assert (
            await f.find_all_access_invites_for_user(world.user_ref_id, _HABITS) == []
        )
        assert (
            await f.find_all_access_invites_for_user(bob, [NamedEntityTag.CHORE.value])
            == []
        )
        assert await f.find_all_access_invites_for_user(bob, []) == []
    await world.execute(
        AcknowledgeAccessInviteUseCase,
        AcknowledgeAccessInviteArgs(access_invite_ref_id=bobs.ref_id),
        as_user=bob,
    )
    async with world.uow() as uow:
        assert (
            await uow.get(FastInfoRepository).find_all_access_invites_for_user(
                bob, _HABITS
            )
            == []
        )


async def requests_are_for_the_owner_until_answered(world: World) -> None:
    """Not for the one asking, nor of other kinds."""
    habit = await a_habit(world)
    bob = await another_user(world, "Bob")
    request_ref_id = await request_access(world, link_to(habit), as_user=bob)

    async with world.uow() as uow:
        f = uow.get(FastInfoRepository)
        [incoming] = await f.find_all_incoming_access_requests(
            world.user_ref_id, _HABITS
        )
        assert await f.find_all_incoming_access_requests(bob, _HABITS) == []
        assert (
            await f.find_all_incoming_access_requests(
                world.user_ref_id, [NamedEntityTag.CHORE.value]
            )
            == []
        )
        assert await f.find_all_incoming_access_requests(world.user_ref_id, []) == []
    assert incoming.ref_id == request_ref_id

    async with world.uow() as uow:
        request = await uow.get_for(AccessRequest).load_by_id(request_ref_id)
        await uow.get_for(AccessRequest).save(
            request.mark_rejected(world.domain_context())
        )
        assert (
            await uow.get(FastInfoRepository).find_all_incoming_access_requests(
                world.user_ref_id, _HABITS
            )
            == []
        )
