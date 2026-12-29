from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.user_streak import UserStreak


T = TypeVar("T", bound="UserStreakOverview")


@_attrs_define
class UserStreakOverview:
    """An overview of the streaks of a user.

    Attributes:
        today (str): A date or possibly a datetime for the application.
        any_task (UserStreak): How a user stands with a streak.
        any_habit (None | Unset | UserStreak):
        vacation_until (None | str | Unset):
    """

    today: str
    any_task: UserStreak
    any_habit: None | Unset | UserStreak = UNSET
    vacation_until: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.user_streak import UserStreak  # noqa: PLC0415

        today = self.today

        any_task = self.any_task.to_dict()

        any_habit: dict[str, Any] | None | Unset
        if isinstance(self.any_habit, Unset):
            any_habit = UNSET
        elif isinstance(self.any_habit, UserStreak):
            any_habit = self.any_habit.to_dict()
        else:
            any_habit = self.any_habit

        vacation_until: None | str | Unset
        if isinstance(self.vacation_until, Unset):
            vacation_until = UNSET
        else:
            vacation_until = self.vacation_until

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "today": today,
                "any_task": any_task,
            }
        )
        if any_habit is not UNSET:
            field_dict["any_habit"] = any_habit
        if vacation_until is not UNSET:
            field_dict["vacation_until"] = vacation_until

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.user_streak import UserStreak  # noqa: PLC0415

        d = dict(src_dict)
        today = d.pop("today")

        any_task = UserStreak.from_dict(d.pop("any_task"))

        def _parse_any_habit(data: object) -> None | Unset | UserStreak:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                any_habit_type_0 = UserStreak.from_dict(data)

                return any_habit_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | Unset | UserStreak, data)

        any_habit = _parse_any_habit(d.pop("any_habit", UNSET))

        def _parse_vacation_until(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        vacation_until = _parse_vacation_until(d.pop("vacation_until", UNSET))

        user_streak_overview = cls(
            today=today,
            any_task=any_task,
            any_habit=any_habit,
            vacation_until=vacation_until,
        )

        user_streak_overview.additional_properties = d
        return user_streak_overview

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
