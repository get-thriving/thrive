"""Tests for changing which nudges the user gets, and when."""

from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.notifications.use_case.load import (
    NotificationsLoadArgs,
    NotificationsLoadUseCase,
)
from jupiter.core.notifications.use_case.update import (
    NotificationSettingsUpdateArgs,
    NotificationSettingsUpdateUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.update_action import UpdateAction


async def test_only_what_changes_is_saved(world: World) -> None:
    """And the rest is as it was."""
    await world.execute(
        NotificationSettingsUpdateUseCase,
        NotificationSettingsUpdateArgs(
            wants_habits_of_the_day=UpdateAction.do_nothing(),
            wants_streak_last_call=UpdateAction.change_to(False),
            habits_of_the_day_time=UpdateAction.change_to(TimeInDay(20, 0)),
            streak_last_call_time=UpdateAction.do_nothing(),
        ),
    )

    result = await world.execute(NotificationsLoadUseCase, NotificationsLoadArgs())
    settings = result.notification_settings
    assert settings.wants_habits_of_the_day
    assert not settings.wants_streak_last_call
    assert settings.habits_of_the_day_time == TimeInDay(20, 0)
    assert settings.streak_last_call_time == TimeInDay(21, 30)
