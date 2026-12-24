"""Tests for the garbage collection of a workspace."""

from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.big_plans.testing.builders import a_big_plan, put_in_status
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    a_big_plan_task,
    a_todo_task,
    inbox_task_collection_ref_id,
    put_task_in_status,
)
from jupiter.core.gc.log import GCLog
from jupiter.core.gc.log_entry import GCLogEntry, GCLogEntryRepository
from jupiter.core.gc.service.gc import GCService
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.push_integrations.sub.email.task import EmailTask
from jupiter.core.push_integrations.sub.slack.task import SlackTask
from jupiter.core.push_integrations.testing.builders import (
    a_slack_task,
    an_email_task,
    inbox_tasks_of,
    with_push_integrations,
)
from jupiter.core.sync_target import SyncTarget
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.entity import CrownEntity
from jupiter.framework.progress_reporter.reporters.noop import NoOpProgressReporter


async def _gc(world: World, *targets: SyncTarget) -> GCLogEntry:
    await GCService(world.time, world.ports.domain_storage_engine).do_it(
        world.domain_context(),
        NoOpProgressReporter(),
        await world.user(),
        await world.workspace(),
        list(targets),
    )
    async with world.uow() as uow:
        log = await uow.get_for(GCLog).load_by_parent(world.workspace_ref_id)
        [entry] = await uow.get(GCLogEntryRepository).find_last(log.ref_id, 1)
    return entry


async def _archived(
    world: World, the_type: type[CrownEntity], ref_id: EntityId
) -> bool:
    async with world.uow() as uow:
        entity: CrownEntity = await uow.get_for(the_type).load_by_id(
            ref_id, allow_archived=True
        )
    return entity.archived


async def test_done_todos_and_their_inbox_tasks_are_archived(world: World) -> None:
    """Those still to do stay, and the run is logged and closed."""
    done = await a_todo_task(world, "Buy milk")
    not_done = await a_todo_task(world, "Skip the gym")
    open_task = await a_todo_task(world, "Call the bank")
    await put_task_in_status(world, done, InboxTaskStatus.DONE)
    await put_task_in_status(world, not_done, InboxTaskStatus.NOT_DONE)

    entry = await _gc(world, SyncTarget.TODO_TASKS)

    for task in (done, not_done):
        assert await _archived(world, InboxTask, task.ref_id)
        assert await _archived(world, TodoTask, task.owner.ref_id)
    assert not await _archived(world, InboxTask, open_task.ref_id)
    assert not await _archived(world, TodoTask, open_task.owner.ref_id)
    assert not entry.opened
    assert entry.gc_targets == [SyncTarget.TODO_TASKS]
    assert {r.ref_id for r in entry.entity_records} == {
        done.ref_id,
        done.owner.ref_id,
        not_done.ref_id,
        not_done.owner.ref_id,
    }


async def test_done_big_plans_are_archived(world: World) -> None:
    """Only for their target."""
    done = await put_in_status(world, await a_big_plan(world), BigPlanStatus.DONE)
    going = await a_big_plan(world, "Learn Welsh")

    await _gc(world, SyncTarget.TODO_TASKS)
    assert not await _archived(world, BigPlan, done.ref_id)

    entry = await _gc(world, SyncTarget.BIG_PLANS)

    assert await _archived(world, BigPlan, done.ref_id)
    assert not await _archived(world, BigPlan, going.ref_id)
    assert [r.ref_id for r in entry.entity_records] == [done.ref_id]


async def test_push_tasks_go_once_their_inbox_tasks_are_finished(world: World) -> None:
    """Done, or archived; once each, whatever number of inbox tasks they have."""
    await with_push_integrations(world)
    finished = await a_slack_task(world, "Can you review the plan?")
    waiting = await a_slack_task(world, "Can you review the budget?")
    email = await an_email_task(world)
    waiting_email = await an_email_task(world, "Dinner on Saturday?")
    [first] = await inbox_tasks_of(world, finished)
    async with world.uow() as uow:
        second_email = await uow.get_for(InboxTask).create(
            InboxTask.new_inbox_task_for_email_task(
                world.domain_context(),
                inbox_task_collection_ref_id=await inbox_task_collection_ref_id(world),
                email_task_ref_id=email.ref_id,
                from_address=email.from_address,
                from_name=email.from_name,
                to_address=email.to_address,
                subject=email.subject,
                body=email.body,
                generation_extra_info=email.generation_extra_info,
            )
        )
        second = await uow.get_for(InboxTask).create(
            InboxTask.new_inbox_task_for_slack_task(
                world.domain_context(),
                inbox_task_collection_ref_id=await inbox_task_collection_ref_id(world),
                slack_task_ref_id=finished.ref_id,
                user=finished.user,
                channel=finished.channel,
                message=finished.message,
                generation_extra_info=finished.generation_extra_info,
            )
        )
    for task in (first, second, second_email, *await inbox_tasks_of(world, email)):
        await put_task_in_status(world, task, InboxTaskStatus.DONE)

    entry = await _gc(world, SyncTarget.SLACK_TASKS, SyncTarget.EMAIL_TASKS)

    assert await _archived(world, SlackTask, finished.ref_id)
    assert not await _archived(world, SlackTask, waiting.ref_id)
    assert await _archived(world, EmailTask, email.ref_id)
    assert not await _archived(world, EmailTask, waiting_email.ref_id)
    assert all(t.archived for t in await inbox_tasks_of(world, finished))
    # Ids are only unique for a type of entity.
    records = [(r.entity_tag, r.ref_id) for r in entry.entity_records]
    other = NamedEntityTag.from_inbox_task()
    assert records.count((NamedEntityTag.SLACK_TASK, finished.ref_id)) == 1
    assert records.count((NamedEntityTag.EMAIL_TASK, email.ref_id)) == 1
    assert (NamedEntityTag.EMAIL_TASK, waiting_email.ref_id) not in records
    assert records.count((other, first.ref_id)) == 1
    assert records.count((other, second.ref_id)) == 1


async def test_a_done_task_of_anything_else_is_archived_alone(world: World) -> None:
    """A big plan's task goes, the big plan stays."""
    big_plan = await a_big_plan(world)
    task = await a_big_plan_task(world, big_plan)
    await put_task_in_status(world, task, InboxTaskStatus.DONE)

    entry = await _gc(world, SyncTarget.TODO_TASKS)

    assert await _archived(world, InboxTask, task.ref_id)
    assert not await _archived(world, BigPlan, big_plan.ref_id)
    assert [r.ref_id for r in entry.entity_records] == [task.ref_id]


async def test_a_done_big_plan_goes_with_its_tasks(world: World) -> None:
    """Each logged."""
    big_plan = await a_big_plan(world)
    task = await a_big_plan_task(world, big_plan)
    await put_in_status(world, big_plan, BigPlanStatus.DONE)

    entry = await _gc(world, SyncTarget.BIG_PLANS)

    assert await _archived(world, InboxTask, task.ref_id)
    assert {r.ref_id for r in entry.entity_records} == {big_plan.ref_id, task.ref_id}
