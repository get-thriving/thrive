"""Tests for nudging a user, once."""

import logging

import pytest
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.testing.builders import a_habit, tasks_of
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.sub.inbox_tasks.testing.builders import put_task_in_status
from jupiter.core.notifications.device_notification_settings import (
    DeviceNotificationSettingsRepository,
)
from jupiter.core.notifications.notification_delivery_status import (
    NotificationDeliveryStatus,
)
from jupiter.core.notifications.notification_kind import NotificationKind
from jupiter.core.notifications.notification_log_entry import (
    NotificationLogEntryRepository,
)
from jupiter.core.notifications.notification_outcome import NotificationOutcome
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.core.notifications.service.nudge_user import NudgeUserService
from jupiter.core.notifications.testing.builders import an_address, log_of, turn_on
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.testing.builders import ANOTHER_BROWSER

_HABITS = NotificationKind.HABITS_OF_THE_DAY
_TRIED = NotificationDeliveryStatus.TRIED
_SENT = NotificationDeliveryStatus.SENT
_GONE = NotificationDeliveryStatus.DEVICE_GONE
_AGAIN = NotificationDeliveryStatus.TO_TRY_AGAIN


async def _nudge(world: World) -> int:
    user = await world.user()
    async with world.uow() as uow:
        devices = await uow.get(DeviceNotificationSettingsRepository).find_all_for_user(
            user.ref_id
        )
    return await NudgeUserService(
        world.ports.domain_storage_engine,
        world.notification_sender,
        world.global_properties.hosting,
    ).do_it(world.domain_context(), user, _HABITS, devices)


async def _statuses(world: World) -> list[NotificationDeliveryStatus]:
    (entry,) = await log_of(world)
    return [delivery.status for delivery in entry.deliveries]


async def _a_habit_to_do(world: World) -> Habit:
    return await a_habit(world, "Read", period=RecurringTaskPeriod.DAILY)


async def _done(world: World, habit: Habit) -> None:
    for task in await tasks_of(world, habit):
        await put_task_in_status(world, task, InboxTaskStatus.DONE)


async def test_every_device_gets_it_once(world: World) -> None:
    """However often it is run on the day."""
    await turn_on(world, "one")
    await turn_on(world, "two", ANOTHER_BROWSER)
    await _a_habit_to_do(world)

    assert await _nudge(world) == 2
    assert await _nudge(world) == 0

    assert [address for address, _ in world.notification_sender.sent] == [
        an_address("one"),
        an_address("two"),
    ]
    (entry,) = await log_of(world)
    assert entry.outcome == NotificationOutcome.NUDGED
    assert str(entry.date) == "2026-06-15"
    assert await _statuses(world) == [_SENT, _SENT]


async def test_nothing_to_say_is_decided_once_too(
    world: World, caplog: pytest.LogCaptureFixture
) -> None:
    """A habit made right after is for tomorrow's nudge. The log says why, each time."""
    await turn_on(world)

    with caplog.at_level(logging.INFO, logger="jupiter"):
        assert await _nudge(world) == 0
        await _a_habit_to_do(world)
        assert await _nudge(world) == 0

    who = f"Not nudging user ref_id={world.user_ref_id} about habits-of-the-day"
    assert [m for m in caplog.messages if m.startswith("Not nudging")] == [
        f"{who}: nothing to say",
        f"{who}: already decided today",
    ]
    (entry,) = await log_of(world)
    assert entry.outcome == NotificationOutcome.NOTHING_TO_SAY
    assert world.notification_sender.sent == []


async def test_the_next_day_is_another_nudge(world: World) -> None:
    """With an entry of its own."""
    await turn_on(world)
    await _nudge(world)
    world.time.advance(days=1)
    await _a_habit_to_do(world)

    assert await _nudge(world) == 1

    assert [str(e.date) for e in await log_of(world)] == ["2026-06-15", "2026-06-16"]


async def test_only_what_did_not_work_is_sent_again(world: World) -> None:
    """To the one device whose push service said so."""
    await turn_on(world, "one")
    await turn_on(world, "two", ANOTHER_BROWSER)
    await _a_habit_to_do(world)
    world.notification_sender.answers = [PushAnswer.TRY_AGAIN, PushAnswer.SENT]

    assert await _nudge(world) == 1
    assert await _statuses(world) == [_AGAIN, _SENT]
    assert await _nudge(world) == 1

    assert await _statuses(world) == [_SENT, _SENT]
    assert [address for address, _ in world.notification_sender.sent] == [
        an_address("one"),
        an_address("two"),
        an_address("one"),
    ]


async def test_what_is_no_longer_true_is_not_sent_again(world: World) -> None:
    """The habit was done in the meantime."""
    await turn_on(world)
    habit = await _a_habit_to_do(world)
    world.notification_sender.answers = [PushAnswer.TRY_AGAIN]
    await _nudge(world)
    await _done(world, habit)

    assert await _nudge(world) == 0

    assert len(world.notification_sender.sent) == 1


async def test_what_broke_halfway_is_not_sent_again(
    world: World, caplog: pytest.LogCaptureFixture
) -> None:
    """It may have been sent. The other devices still get theirs, and it is logged."""
    await turn_on(world, "one")
    await turn_on(world, "two", ANOTHER_BROWSER)
    await _a_habit_to_do(world)
    world.notification_sender.answers = [RuntimeError("Broken")]

    with caplog.at_level(logging.ERROR):
        assert await _nudge(world) == 1

    assert await _statuses(world) == [_TRIED, _SENT]
    assert "Could not nudge device" in caplog.text
    assert await _nudge(world) == 0


async def test_a_device_that_is_gone_is_written_down(world: World) -> None:
    """And is not a device to send to anymore."""
    await turn_on(world)
    await _a_habit_to_do(world)
    world.notification_sender.answers = [PushAnswer.DEVICE_GONE]

    assert await _nudge(world) == 0

    assert await _statuses(world) == [_GONE]


async def test_an_answer_with_no_entry_left_is_dropped(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The account was closed while the nudge was on its way."""
    await turn_on(world)
    await _a_habit_to_do(world)
    send = world.notification_sender.send

    async def close_then_send(*args: object, **kwargs: object) -> PushAnswer:
        (entry,) = await log_of(world)
        async with world.uow() as uow:
            await uow.get(NotificationLogEntryRepository).remove(entry.key)
        return await send(*args, **kwargs)  # type: ignore[arg-type]

    monkeypatch.setattr(world.notification_sender, "send", close_then_send)

    assert await _nudge(world) == 1
    assert await log_of(world) == []
