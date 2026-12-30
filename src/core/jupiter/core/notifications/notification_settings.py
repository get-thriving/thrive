"""Which nudges a user gets, and when."""

import abc
from typing import Final, assert_never

from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.notifications.notification_kind import NotificationKind
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    ParentLink,
    StubEntity,
    create_entity_action,
    entity,
    update_entity_action,
)
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import StubEntityRepository
from jupiter.framework.update_action import UpdateAction

DEFAULT_HABITS_OF_THE_DAY_TIME: Final[TimeInDay] = TimeInDay(19, 0)
DEFAULT_STREAK_LAST_CALL_TIME: Final[TimeInDay] = TimeInDay(21, 30)

# A nudge is decided every ten minutes and never past midnight, so one asked for any
# later might never come.
LATEST_TIME: Final[TimeInDay] = TimeInDay(23, 45)

# How long after its time a nudge may still go out, when we were down at its time.
_CATCH_UP_MINS: Final[int] = 60


@entity("User")
class NotificationSettings(StubEntity):
    """Which nudges a user gets, and when on the clock of where they live.

    It is the same for all of their devices. Whether a device gets any at all is for
    each device to say (`DeviceNotificationSettings`).
    """

    user: ParentLink
    wants_habits_of_the_day: bool
    wants_streak_last_call: bool
    habits_of_the_day_time: TimeInDay
    streak_last_call_time: TimeInDay

    @staticmethod
    @create_entity_action
    def new_notification_settings(
        ctx: DomainContext, user_ref_id: EntityId
    ) -> "NotificationSettings":
        """Create the settings of a user: every kind, at the times most people want."""
        return NotificationSettings._create(
            ctx,
            user=ParentLink(user_ref_id),
            wants_habits_of_the_day=True,
            wants_streak_last_call=True,
            habits_of_the_day_time=DEFAULT_HABITS_OF_THE_DAY_TIME,
            streak_last_call_time=DEFAULT_STREAK_LAST_CALL_TIME,
        )

    @update_entity_action
    def update(
        self,
        ctx: DomainContext,
        wants_habits_of_the_day: UpdateAction[bool],
        wants_streak_last_call: UpdateAction[bool],
        habits_of_the_day_time: UpdateAction[TimeInDay],
        streak_last_call_time: UpdateAction[TimeInDay],
    ) -> "NotificationSettings":
        """Change which kinds the user gets, and when."""
        for time in (habits_of_the_day_time, streak_last_call_time):
            if time.should_change and time.just_the_value > LATEST_TIME:
                raise InputValidationError(
                    f"A notification can come at {LATEST_TIME} at the latest"
                )
        return self._new_version(
            ctx,
            wants_habits_of_the_day=wants_habits_of_the_day.or_else(
                self.wants_habits_of_the_day
            ),
            wants_streak_last_call=wants_streak_last_call.or_else(
                self.wants_streak_last_call
            ),
            habits_of_the_day_time=habits_of_the_day_time.or_else(
                self.habits_of_the_day_time
            ),
            streak_last_call_time=streak_last_call_time.or_else(
                self.streak_last_call_time
            ),
        )

    def wants(self, kind: NotificationKind) -> bool:
        """Whether the user wants a kind of nudge at all."""
        if kind == NotificationKind.HABITS_OF_THE_DAY:
            return self.wants_habits_of_the_day
        elif kind == NotificationKind.STREAK_LAST_CALL:
            return self.wants_streak_last_call
        else:
            assert_never(kind)

    def time_of(self, kind: NotificationKind) -> TimeInDay:
        """When the user wants a kind of nudge."""
        if kind == NotificationKind.HABITS_OF_THE_DAY:
            return self.habits_of_the_day_time
        elif kind == NotificationKind.STREAK_LAST_CALL:
            return self.streak_last_call_time
        else:
            assert_never(kind)

    def is_time_for(self, kind: NotificationKind, local_time: TimeInDay) -> bool:
        """Whether a kind of nudge may go out at a time of the user's day.

        That is from its time on, and for an hour at most. The hour can't run into the
        next day, as a time of that day comes before it.
        """
        mins_since = _mins_of(local_time) - _mins_of(self.time_of(kind))
        return 0 <= mins_since < _CATCH_UP_MINS


def _mins_of(time: TimeInDay) -> int:
    return time.hour * 60 + time.minute


class NotificationSettingsRepository(
    StubEntityRepository[NotificationSettings], abc.ABC
):
    """A repository of which nudges users get, and when."""

    @abc.abstractmethod
    async def find_all_for_users(
        self, user_ref_ids: list[EntityId]
    ) -> list[NotificationSettings]:
        """Find the settings of several users, in one go."""
