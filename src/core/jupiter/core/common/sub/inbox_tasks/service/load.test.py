"""Tests for loading an inbox task with the entities around it."""

import pytest
from jupiter.core.apps.chores.testing.builders import a_chore, a_chore_stack
from jupiter.core.apps.habits.testing.builders import a_habit, a_habit_stack
from jupiter.core.apps.journals.testing.builders import a_journal
from jupiter.core.apps.metrics.testing.builders import a_metric
from jupiter.core.apps.prm.sub.person.sub.occasion.kind import OccasionKind
from jupiter.core.apps.prm.testing.builders import a_person, an_occasion
from jupiter.core.apps.time_plans.testing.builders import a_time_plan
from jupiter.core.apps.working_mem.testing.builders import the_collection
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.sub.access.sub.status.root import AccessStatusRepository
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.inbox_tasks.name import InboxTaskName
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.service.load import (
    InboxTaskLoadResult,
    InboxTaskLoadService,
)
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_big_plan,
    a_big_plan_task,
    a_chore_task,
    a_todo_task,
    inbox_task_collection_ref_id,
    store_chore_task,
    store_habit_task,
)
from jupiter.core.push_integrations.testing.builders import (
    a_slack_task,
    an_email_task,
    inbox_tasks_of,
    with_push_integrations,
)
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_todo_task_comes_with_its_todo(world: World) -> None:
    """And with the user who owns it."""
    task = await a_todo_task(world)

    async with world.uow() as uow:
        result = await InboxTaskLoadService().do_it(
            uow, task, user_ref_id=world.user_ref_id
        )

    assert result.inbox_task.ref_id == task.ref_id
    assert result.todo_task is not None
    assert result.todo_task.ref_id == task.owner.ref_id
    assert result.chore is None
    assert result.big_plan is None
    assert result.owner.ref_id == world.user_ref_id


async def test_a_task_whose_owner_has_no_owner_user_is_not_loaded(
    world: World,
) -> None:
    """Without anyone to stand in for the owner either."""
    task = await a_todo_task(world)
    async with world.uow() as uow:
        repository = uow.get(AccessStatusRepository)
        for status in await repository.find_all_for_entity(task.owner):
            await repository.remove(status.raw_key)

    async with world.uow() as uow:
        with pytest.raises(EntityNotFoundError, match="owner user of inbox task"):
            await InboxTaskLoadService().do_it(uow, task)


async def test_a_generated_task_comes_with_its_source(world: World) -> None:
    """A chore's with its chore, a big plan's with its plan."""
    chore_task = await a_chore_task(world)
    big_plan = await a_big_plan(world)
    big_plan_task = await a_big_plan_task(world, big_plan)

    async with world.uow() as uow:
        for_chore = await InboxTaskLoadService().do_it(uow, chore_task)
        for_big_plan = await InboxTaskLoadService().do_it(
            uow, big_plan_task, user_ref_id=world.user_ref_id
        )

    assert for_chore.chore is not None
    assert for_chore.chore.ref_id == chore_task.owner.ref_id
    assert for_chore.chore_stack is None
    assert for_chore.todo_task is None
    assert for_chore.access_status is None
    assert for_big_plan.big_plan is not None
    assert for_big_plan.big_plan.ref_id == big_plan.ref_id


async def test_the_task_of_an_email_or_slack_task_comes_with_it(
    world: World,
) -> None:
    """And with nothing else it could be for."""
    await with_push_integrations(world)
    email = await an_email_task(world)
    slack = await a_slack_task(world)
    [email_task] = await inbox_tasks_of(world, email)
    [slack_task] = await inbox_tasks_of(world, slack)

    async with world.uow() as uow:
        for_email = await InboxTaskLoadService().do_it(uow, email_task)
        for_slack = await InboxTaskLoadService().do_it(uow, slack_task)

    assert for_email.email_task is not None
    assert for_email.email_task.ref_id == email.ref_id
    assert for_email.slack_task is None
    assert for_email.todo_task is None
    assert for_slack.slack_task is not None
    assert for_slack.slack_task.ref_id == slack.ref_id
    assert for_slack.email_task is None


_AT = Timestamp.from_components(2026, 6, 15, 9, 0)


async def _stored(world: World, task: InboxTask) -> InboxTask:
    async with world.uow() as uow:
        return await uow.get_for(InboxTask).create(task)


async def _load(world: World, task: InboxTask) -> InboxTaskLoadResult:
    async with world.uow() as uow:
        return await InboxTaskLoadService().do_it(
            uow, task, user_ref_id=world.user_ref_id
        )


async def test_a_working_memory_task_is_the_users_own(world: World) -> None:
    """Working memory has no owner of its own, so it is the user's."""
    collection = await the_collection(world)
    task = await _stored(
        world,
        InboxTask.new_inbox_task_for_working_mem_cleanup(
            make_domain_context(_AT),
            inbox_task_collection_ref_id=await inbox_task_collection_ref_id(world),
            name=InboxTaskName("Clean up"),
            due_date=None,
            working_mem_collection_ref_id=collection.ref_id,
            recurring_task_timeline="2026:W25",
            recurring_task_gen_right_now=_AT,
        ),
    )

    result = await _load(world, task)

    assert result.working_mem_collection is not None
    assert result.working_mem_collection.ref_id == collection.ref_id
    assert result.owner.ref_id == world.user_ref_id


async def test_a_planning_task_comes_with_its_time_plan(world: World) -> None:
    """And with no journal."""
    time_plan = await a_time_plan(world)
    task = await _stored(
        world,
        InboxTask.new_inbox_task_for_time_plan(
            make_domain_context(_AT),
            inbox_task_collection_ref_id=await inbox_task_collection_ref_id(world),
            name=InboxTaskName("Plan the week"),
            eisen=Eisen.REGULAR,
            difficulty=Difficulty.EASY,
            actionable_date=None,
            due_date=None,
            time_plan_ref_id=time_plan.ref_id,
            recurring_task_timeline="2026:W25",
            recurring_task_gen_right_now=_AT,
        ),
    )

    result = await _load(world, task)

    assert result.time_plan is not None
    assert result.time_plan.ref_id == time_plan.ref_id
    assert result.journal is None


async def test_a_habit_task_comes_with_its_habit_and_stack(world: World) -> None:
    """The stack the habit is in."""
    habit = await a_habit(world)
    stack = await a_habit_stack(world, "Morning routine", habit)
    task = await store_habit_task(world, habit.ref_id, at=_AT)

    result = await _load(world, task)

    assert result.habit is not None
    assert result.habit.ref_id == habit.ref_id
    assert result.habit_stack is not None
    assert result.habit_stack.ref_id == stack.ref_id


async def test_a_chore_task_comes_with_its_chores_stack(world: World) -> None:
    """When the chore is in one."""
    chore = await a_chore(world)
    stack = await a_chore_stack(world, "Saturday cleaning", chore)
    task = await store_chore_task(world, chore.ref_id, at=_AT)

    result = await _load(world, task)

    assert result.chore_stack is not None
    assert result.chore_stack.ref_id == stack.ref_id


async def test_a_writing_task_comes_with_its_journal(world: World) -> None:
    """And with no time plan."""
    journal = await a_journal(world)
    task = await _stored(
        world,
        InboxTask.new_inbox_task_for_journal(
            make_domain_context(_AT),
            inbox_task_collection_ref_id=await inbox_task_collection_ref_id(world),
            name=InboxTaskName("Write"),
            eisen=Eisen.REGULAR,
            difficulty=Difficulty.EASY,
            actionable_date=None,
            due_date=None,
            journal_ref_id=journal.ref_id,
            recurring_task_timeline="2026:W25",
            recurring_task_gen_right_now=_AT,
        ),
    )

    result = await _load(world, task)

    assert result.journal is not None
    assert result.journal.ref_id == journal.ref_id
    assert result.time_plan is None


async def test_a_collection_task_comes_with_its_metric(world: World) -> None:
    """The metric to collect a value for."""
    metric = await a_metric(world)
    task = await _stored(
        world,
        InboxTask.new_inbox_task_for_metric_collection(
            make_domain_context(_AT),
            inbox_task_collection_ref_id=await inbox_task_collection_ref_id(world),
            name=InboxTaskName("Weight"),
            eisen=Eisen.REGULAR,
            difficulty=Difficulty.EASY,
            actionable_date=None,
            due_date=None,
            metric_ref_id=metric.ref_id,
            recurring_task_timeline="2026:W25",
            recurring_task_gen_right_now=_AT,
        ),
    )

    result = await _load(world, task)

    assert result.metric is not None
    assert result.metric.ref_id == metric.ref_id


async def test_an_occasion_task_comes_with_the_occasion_and_its_person(
    world: World,
) -> None:
    """The person whose occasion it is."""
    person = await a_person(world)
    occasion = await an_occasion(world, person)
    task = await _stored(
        world,
        InboxTask.new_inbox_task_for_person_occasion(
            make_domain_context(_AT),
            inbox_task_collection_ref_id=await inbox_task_collection_ref_id(world),
            name=InboxTaskName("Birthday"),
            due_date=ADate.from_str("2026-12-09"),
            occasion_kind=OccasionKind.BIRTHDAY,
            occasion_person_name=ContactName("Grace Hopper"),
            occasion_ref_id=occasion.ref_id,
            recurring_task_timeline="2026",
            recurring_task_gen_right_now=_AT,
            preparation_days_cnt=3,
        ),
    )

    result = await _load(world, task)

    assert result.occasion is not None
    assert result.occasion.ref_id == occasion.ref_id
    assert result.person is not None
    assert result.person.ref_id == person.ref_id


async def test_a_catch_up_task_comes_with_its_person(world: World) -> None:
    """And with no occasion."""
    person = await a_person(world)
    task = await _stored(
        world,
        InboxTask.new_inbox_task_for_person_catch_up(
            make_domain_context(_AT),
            inbox_task_collection_ref_id=await inbox_task_collection_ref_id(world),
            name=InboxTaskName("Grace Hopper"),
            eisen=Eisen.REGULAR,
            difficulty=Difficulty.EASY,
            recurring_task_gen_right_now=_AT,
            actionable_date=None,
            due_date=None,
            person_ref_id=person.ref_id,
            recurring_task_timeline="2026:W25",
        ),
    )

    result = await _load(world, task)

    assert result.person is not None
    assert result.person.ref_id == person.ref_id
    assert result.occasion is None
