"""Tests for nudging every user whose time has come."""

import logging

import pytest
from jupiter.core.apps.habits.testing.builders import a_habit
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.timezone import Timezone
from jupiter.core.features import UserFeature
from jupiter.core.gamification.testing.builders import do_a_task_on
from jupiter.core.notifications.notification import Notification
from jupiter.core.notifications.notification_kind import NotificationKind
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.core.notifications.service.decide_nudge import DecideNudgeService
from jupiter.core.notifications.testing.builders import (
    an_address,
    log_of,
    run_the_cron,
    switch,
    turn_on,
)
from jupiter.core.notifications.use_case.update import (
    NotificationSettingsUpdateArgs,
    NotificationSettingsUpdateUseCase,
)
from jupiter.core.testing.world import World
from jupiter.core.users.root import User
from jupiter.core.users.sub.device.testing.builders import register
from jupiter.core.users.testing.timezones import NEW_YORK, SYDNEY, move_to
from jupiter.core.users.use_case.change_feature_flags import (
    UserChangeFeatureFlagsArgs,
    UserChangeFeatureFlagsUseCase,
)
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.update_action import UpdateAction

_DAILY = RecurringTaskPeriod.DAILY


def _at(world: World, day: int, hour: int, minute: int = 0) -> None:
    """Move to a time of June, in UTC."""
    world.time.set(Timestamp.from_components(2026, 6, day, hour, minute))


async def test_the_evening_of_someone_with_a_streak_and_a_habit(world: World) -> None:
    """The habits at seven, the streak at half past nine, and that's it."""
    await world.execute(
        UserChangeFeatureFlagsUseCase,
        UserChangeFeatureFlagsArgs(feature_flags={UserFeature.GAMIFICATION}),
    )
    await do_a_task_on(world, 15, 16, 17)
    _at(world, 18, 8)
    await turn_on(world)
    await a_habit(world, "Read", period=_DAILY)

    # London is an hour ahead of UTC in June. The cron runs all day.
    seen = {}
    for hour in range(8, 23):
        for minute in range(0, 60, 10):
            _at(world, 18, hour, minute)
            before = len(world.notification_sender.sent)
            await run_the_cron(world)
            for title in world.notification_sender.titles[before:]:
                seen[title] = f"{hour + 1}:{minute:02}"

    assert seen == {
        "1 habit left today": "19:00",
        "Your 3-day streak ends at midnight": "21:30",
    }


@pytest.mark.parametrize(
    ("timezone", "day", "hour"), [(NEW_YORK, 15, 23), (SYDNEY, 16, 9)]
)
async def test_seven_is_seven_where_the_user_lives(
    world: World, timezone: Timezone, day: int, hour: int
) -> None:
    """Four hours behind UTC in New York, and ten ahead in Sydney."""
    await move_to(world, timezone)
    _at(world, day, hour - 1, 50)
    await turn_on(world)
    await a_habit(world, "Read", period=_DAILY)

    await run_the_cron(world)
    assert world.notification_sender.sent == []

    _at(world, day, hour)
    await run_the_cron(world)
    assert world.notification_sender.titles == ["1 habit left today"]


async def test_after_an_hour_down_it_is_too_late(world: World) -> None:
    """Nobody wants it at bedtime. Up to then it still goes out."""
    await turn_on(world)
    await a_habit(world, "Read", period=_DAILY)

    _at(world, 15, 19, 0)
    await run_the_cron(world)
    assert world.notification_sender.sent == []
    assert await log_of(world) == []

    _at(world, 15, 18, 50)
    await run_the_cron(world)
    assert len(world.notification_sender.sent) == 1


async def test_what_did_not_work_is_sent_on_the_next_run(world: World) -> None:
    """Once."""
    await turn_on(world)
    await a_habit(world, "Read", period=_DAILY)
    world.notification_sender.answers = [PushAnswer.TRY_AGAIN]

    for minute in (0, 10, 20):
        _at(world, 15, 18, minute)
        await run_the_cron(world)

    assert len(world.notification_sender.sent) == 2


async def test_who_wants_nothing_is_not_looked_at(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With no device that is on, or no wish for it, their day is not loaded."""
    grace, _ = await world.sign_up(EmailAddress("grace@example.com"))
    await register(world, as_user=grace)
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"))
    await switch(world, await turn_on(world, as_user=bob), is_on=False, as_user=bob)
    await turn_on(world, "two")
    await world.execute(
        NotificationSettingsUpdateUseCase,
        NotificationSettingsUpdateArgs(
            wants_habits_of_the_day=UpdateAction.change_to(False),
            wants_streak_last_call=UpdateAction.do_nothing(),
            habits_of_the_day_time=UpdateAction.do_nothing(),
            streak_last_call_time=UpdateAction.do_nothing(),
        ),
    )

    async def fail(*args: object, **kwargs: object) -> None:
        raise AssertionError("Nobody's day should be looked at")

    monkeypatch.setattr(DecideNudgeService, "do_it", fail)
    _at(world, 15, 18)
    await run_the_cron(world)

    assert await log_of(world) == []
    assert await log_of(world, grace) == []
    assert await log_of(world, bob) == []


async def test_one_that_fails_does_not_keep_the_others_waiting(
    world: World, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    """The failure is logged, by the id of the user alone."""
    grace, _ = await world.sign_up(EmailAddress("grace@example.com"))
    await turn_on(world, "one")
    await turn_on(world, "two", as_user=grace)
    for user in (world.user_ref_id, grace):
        await a_habit(world, "Read", period=_DAILY, as_user=user)
    decide = DecideNudgeService.do_it

    async def fail_for_one(
        self: DecideNudgeService,
        uow: DomainUnitOfWork,
        user: User,
        kind: NotificationKind,
        right_now: Timestamp,
    ) -> Notification | None:
        if user.ref_id == world.user_ref_id:
            raise RuntimeError("Bad data")
        return await decide(self, uow, user, kind, right_now)

    monkeypatch.setattr(DecideNudgeService, "do_it", fail_for_one)
    _at(world, 15, 18)
    with caplog.at_level(logging.INFO, logger="jupiter"):
        await run_the_cron(world)

    assert [address for address, _ in world.notification_sender.sent] == [
        an_address("two")
    ]
    assert f"failed for user ref_id={world.user_ref_id}" in caplog.text
    assert "due=2 nudged=1 failed=1" in caplog.text
