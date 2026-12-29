"""Tests for making a metric's collection tasks again."""

import pytest
from jupiter.core.apps.metrics.testing.builders import a_metric, metric_link
from jupiter.core.apps.metrics.use_case.regen import (
    MetricRegenArgs,
    MetricRegenUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    inbox_task_collection_ref_id,
)
from jupiter.core.testing.world import World
from jupiter.core.users.testing.timezones import spend_the_evening_in_new_york
from jupiter.framework.base.adate import ADate


async def test_a_lost_collection_task_is_made_again(world: World) -> None:
    """Regenerating fills in what is missing for the period."""
    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)
    async with world.uow() as uow:
        (task,) = await uow.get_for(InboxTask).find_all_generic(
            allow_archived=True, owner=metric_link(metric)
        )
        await uow.get_for(InboxTask).remove(world.domain_context(), task.ref_id)

    await world.execute(MetricRegenUseCase, MetricRegenArgs(ref_id=metric.ref_id))

    async with world.uow() as uow:
        tasks = await uow.get_for(InboxTask).find_all_generic(
            allow_archived=True, owner=metric_link(metric)
        )
    assert len(tasks) == 1


async def test_a_reader_cannot_regenerate(world: World) -> None:
    """It changes the metric's tasks."""
    bob = await another_user(world)
    metric = await a_metric(world)
    await invite(world, metric_link(metric), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            MetricRegenUseCase, MetricRegenArgs(ref_id=metric.ref_id), as_user=bob
        )


async def test_a_writer_regenerates_a_shared_metric(world: World) -> None:
    """In the owner's workspace, where the metric and its tasks are."""
    bob = await another_user(world)
    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)
    await invite(world, metric_link(metric), bob, level=AccessLevel.WRITER)
    async with world.uow() as uow:
        (task,) = await uow.get_for(InboxTask).find_all_generic(
            allow_archived=True, owner=metric_link(metric)
        )
        await uow.get_for(InboxTask).remove(world.domain_context(), task.ref_id)

    await world.execute(
        MetricRegenUseCase, MetricRegenArgs(ref_id=metric.ref_id), as_user=bob
    )

    async with world.uow() as uow:
        (task,) = await uow.get_for(InboxTask).find_all_generic(
            allow_archived=True, owner=metric_link(metric)
        )
    assert task.inbox_task_collection.ref_id == await inbox_task_collection_ref_id(
        world
    )


async def test_a_writer_regenerates_it_for_the_day_of_its_owner(world: World) -> None:
    """Even when it is already the next day for the writer."""
    bob = await another_user(world)
    await spend_the_evening_in_new_york(world)
    metric = await a_metric(world, collection_period=RecurringTaskPeriod.DAILY)
    await invite(world, metric_link(metric), bob, level=AccessLevel.WRITER)

    await world.execute(
        MetricRegenUseCase, MetricRegenArgs(ref_id=metric.ref_id), as_user=bob
    )

    async with world.uow() as uow:
        (task,) = await uow.get_for(InboxTask).find_all_generic(
            allow_archived=True, owner=metric_link(metric)
        )
    assert task.due_date == ADate.from_str("2026-06-30")
