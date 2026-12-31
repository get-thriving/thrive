from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.notification_settings_update_args_habits_of_the_day_time import (
        NotificationSettingsUpdateArgsHabitsOfTheDayTime,
    )
    from ..models.notification_settings_update_args_streak_last_call_time import (
        NotificationSettingsUpdateArgsStreakLastCallTime,
    )
    from ..models.notification_settings_update_args_wants_habits_of_the_day import (
        NotificationSettingsUpdateArgsWantsHabitsOfTheDay,
    )
    from ..models.notification_settings_update_args_wants_streak_last_call import (
        NotificationSettingsUpdateArgsWantsStreakLastCall,
    )


T = TypeVar("T", bound="NotificationSettingsUpdateArgs")


@_attrs_define
class NotificationSettingsUpdateArgs:
    """NotificationSettingsUpdate args.

    Attributes:
        wants_habits_of_the_day (NotificationSettingsUpdateArgsWantsHabitsOfTheDay):
        wants_streak_last_call (NotificationSettingsUpdateArgsWantsStreakLastCall):
        habits_of_the_day_time (NotificationSettingsUpdateArgsHabitsOfTheDayTime):
        streak_last_call_time (NotificationSettingsUpdateArgsStreakLastCallTime):
    """

    wants_habits_of_the_day: NotificationSettingsUpdateArgsWantsHabitsOfTheDay
    wants_streak_last_call: NotificationSettingsUpdateArgsWantsStreakLastCall
    habits_of_the_day_time: NotificationSettingsUpdateArgsHabitsOfTheDayTime
    streak_last_call_time: NotificationSettingsUpdateArgsStreakLastCallTime
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        wants_habits_of_the_day = self.wants_habits_of_the_day.to_dict()

        wants_streak_last_call = self.wants_streak_last_call.to_dict()

        habits_of_the_day_time = self.habits_of_the_day_time.to_dict()

        streak_last_call_time = self.streak_last_call_time.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "wants_habits_of_the_day": wants_habits_of_the_day,
                "wants_streak_last_call": wants_streak_last_call,
                "habits_of_the_day_time": habits_of_the_day_time,
                "streak_last_call_time": streak_last_call_time,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.notification_settings_update_args_habits_of_the_day_time import (
            NotificationSettingsUpdateArgsHabitsOfTheDayTime,  # noqa: PLC0415
        )
        from ..models.notification_settings_update_args_streak_last_call_time import (
            NotificationSettingsUpdateArgsStreakLastCallTime,  # noqa: PLC0415
        )
        from ..models.notification_settings_update_args_wants_habits_of_the_day import (
            NotificationSettingsUpdateArgsWantsHabitsOfTheDay,  # noqa: PLC0415
        )
        from ..models.notification_settings_update_args_wants_streak_last_call import (
            NotificationSettingsUpdateArgsWantsStreakLastCall,  # noqa: PLC0415
        )

        d = dict(src_dict)
        wants_habits_of_the_day = NotificationSettingsUpdateArgsWantsHabitsOfTheDay.from_dict(
            d.pop("wants_habits_of_the_day")
        )

        wants_streak_last_call = NotificationSettingsUpdateArgsWantsStreakLastCall.from_dict(
            d.pop("wants_streak_last_call")
        )

        habits_of_the_day_time = NotificationSettingsUpdateArgsHabitsOfTheDayTime.from_dict(
            d.pop("habits_of_the_day_time")
        )

        streak_last_call_time = NotificationSettingsUpdateArgsStreakLastCallTime.from_dict(
            d.pop("streak_last_call_time")
        )

        notification_settings_update_args = cls(
            wants_habits_of_the_day=wants_habits_of_the_day,
            wants_streak_last_call=wants_streak_last_call,
            habits_of_the_day_time=habits_of_the_day_time,
            streak_last_call_time=streak_last_call_time,
        )

        notification_settings_update_args.additional_properties = d
        return notification_settings_update_args

    @property
    def additional_keys(self) -> list[str]:
        return list(self.additional_properties.keys())

    def __getitem__(self, key: str) -> Any:
        return self.additional_properties[key]

    def __setitem__(self, key: str, value: Any) -> None:
        self.additional_properties[key] = value

    def __delitem__(self, key: str) -> None:
        del self.additional_properties[key]

    def __contains__(self, key: str) -> bool:
        return key in self.additional_properties
