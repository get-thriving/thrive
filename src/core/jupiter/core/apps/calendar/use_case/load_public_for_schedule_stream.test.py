"""Tests for loading the calendar of a published schedule stream, as anyone."""

import pytest
from jupiter.core.apps.calendar.service.load_for_date_and_period import (
    CalendarLoadForDateAndPeriodResult,
)
from jupiter.core.apps.calendar.testing.builders import a_full_week
from jupiter.core.apps.calendar.use_case.load_public_for_schedule_stream import (
    CalendarLoadPublicForScheduleStreamArgs,
    CalendarLoadPublicForScheduleStreamUseCase,
)
from jupiter.core.apps.calendar.use_case.update_settings import (
    CalendarUpdateSettingsArgs,
    CalendarUpdateSettingsUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.common.sub.publish.sub.entity.external_id import PublishExternalId
from jupiter.core.common.sub.publish.sub.entity.root import PublishEntity
from jupiter.core.common.sub.publish.testing.builders import (
    publish_domain_ref_id,
    publish_entity,
)
from jupiter.core.common.sub.time_events.testing.builders import (
    a_schedule_stream,
    an_event_full_days,
    an_event_in_day,
)
from jupiter.core.common.timezone import Timezone
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction


def _stream(ref_id: EntityId) -> EntityLink:
    return EntityLink.std(NamedEntityTag.SCHEDULE_STREAM.value, ref_id)


async def _load(
    world: World,
    external_id: PublishExternalId,
    period: RecurringTaskPeriod = RecurringTaskPeriod.WEEKLY,
    stats_subperiod: RecurringTaskPeriod | None = None,
) -> CalendarLoadForDateAndPeriodResult:
    return await world.execute(
        CalendarLoadPublicForScheduleStreamUseCase,
        CalendarLoadPublicForScheduleStreamArgs(
            external_id=external_id,
            right_now=ADate.from_str("2026-06-15"),
            period=period,
            stats_subperiod=stats_subperiod,
        ),
        as_user=AS_GUEST,
    )


async def test_only_the_events_of_the_stream_are_shown(world: World) -> None:
    """Nothing else of the workspace, and none of its extra timezones."""
    week = await a_full_week(world)
    other_stream = await a_schedule_stream(world)
    await an_event_in_day(world, other_stream, "2026-06-16")
    await world.execute(
        CalendarUpdateSettingsUseCase,
        CalendarUpdateSettingsArgs(
            additional_timezones=UpdateAction.change_to([Timezone("Asia/Tokyo")])
        ),
    )
    published = await publish_entity(world, _stream(week.stream_ref_id), activate=True)

    result = await _load(world, published.external_id)

    entries = result.entries
    assert entries is not None
    assert [e.event.ref_id for e in entries.schedule_event_in_day_entries] == [
        week.event_in_day_ref_id
    ]
    assert [e.event.ref_id for e in entries.schedule_event_full_days_entries] == [
        week.event_full_days_ref_id
    ]
    assert entries.big_plan_entries == []
    assert entries.todo_task_entries == []
    assert entries.habit_entries == []
    assert entries.chore_entries == []
    assert entries.time_plan_activity_entries == []
    assert entries.person_occasion_entries == []
    assert entries.vacation_entries == []
    assert entries.big_plan_milestone_entries == []
    assert result.additional_timezones == []


async def test_only_the_events_of_the_stream_are_counted(world: World) -> None:
    """By the days they overlap, for events of whole days."""
    week = await a_full_week(world)
    other_stream = await a_schedule_stream(world)
    await an_event_in_day(world, other_stream, "2026-06-15")
    await an_event_full_days(world, other_stream, "2026-06-15")
    published = await publish_entity(world, _stream(week.stream_ref_id), activate=True)

    result = await _load(
        world, published.external_id, stats_subperiod=RecurringTaskPeriod.DAILY
    )

    assert result.stats is not None
    days = result.stats.per_subperiod
    assert [d.schedule_event_in_day_cnt for d in days] == [1, 0, 0, 0, 0, 0, 0]
    assert [d.schedule_event_full_days_cnt for d in days] == [0, 1, 1, 0, 0, 0, 0]
    assert all(d.habit_cnt == 0 and d.vacation_cnt == 0 for d in days)


async def test_a_month_of_the_stream_is_only_counted(world: World) -> None:
    """With no entries, as for its owner."""
    week = await a_full_week(world)
    published = await publish_entity(world, _stream(week.stream_ref_id), activate=True)

    result = await _load(
        world,
        published.external_id,
        RecurringTaskPeriod.MONTHLY,
        RecurringTaskPeriod.WEEKLY,
    )

    assert result.entries is None
    assert result.stats is not None
    assert sum(w.schedule_event_in_day_cnt for w in result.stats.per_subperiod) == 1


async def test_a_draft_is_not_loaded(world: World) -> None:
    """Only a stream that was made public."""
    stream = await a_schedule_stream(world)
    draft = await publish_entity(world, _stream(stream))

    with pytest.raises(InputValidationError, match="not active"):
        await _load(world, draft.external_id)


async def test_something_else_published_is_not_loaded(world: World) -> None:
    """A published chore is not a schedule stream."""
    published = await publish_entity(world, activate=True)

    with pytest.raises(InputValidationError, match="does not refer to a schedule"):
        await _load(world, published.external_id)


async def test_a_stream_of_another_workspace_is_not_loaded(world: World) -> None:
    """A publish entity of one workspace cannot show another's stream."""
    bob = await another_user(world)
    bobs_stream = await a_schedule_stream(world, as_user=bob)
    ctx = world.domain_context()
    async with world.uow() as uow:
        stray = await uow.get_for(PublishEntity).create(
            PublishEntity.new_publish_entity(
                ctx, await publish_domain_ref_id(world), _stream(bobs_stream)
            ).activate(ctx)
        )

    with pytest.raises(InputValidationError, match="workspace schedule stream"):
        await _load(world, stray.external_id)


@pytest.mark.parametrize(
    ("period", "subperiod"),
    [
        (RecurringTaskPeriod.DAILY, RecurringTaskPeriod.DAILY),
        (RecurringTaskPeriod.WEEKLY, RecurringTaskPeriod.YEARLY),
    ],
)
async def test_stats_are_by_a_smaller_period(
    world: World, period: RecurringTaskPeriod, subperiod: RecurringTaskPeriod
) -> None:
    """Checked before anything is loaded."""
    with pytest.raises(InputValidationError):
        await _load(world, PublishExternalId.new_external_id(), period, subperiod)
