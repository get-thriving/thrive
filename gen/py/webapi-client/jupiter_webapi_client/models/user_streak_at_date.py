from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="UserStreakAtDate")


@_attrs_define
class UserStreakAtDate:
    """What a day was for the streaks of a user.

    Attributes:
        date (str): A date or possibly a datetime for the application.
        inbox_task_cnt (int):
        habit_inbox_task_cnt (int):
        is_vacation (bool):
    """

    date: str
    inbox_task_cnt: int
    habit_inbox_task_cnt: int
    is_vacation: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        date = self.date

        inbox_task_cnt = self.inbox_task_cnt

        habit_inbox_task_cnt = self.habit_inbox_task_cnt

        is_vacation = self.is_vacation

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "date": date,
                "inbox_task_cnt": inbox_task_cnt,
                "habit_inbox_task_cnt": habit_inbox_task_cnt,
                "is_vacation": is_vacation,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        date = d.pop("date")

        inbox_task_cnt = d.pop("inbox_task_cnt")

        habit_inbox_task_cnt = d.pop("habit_inbox_task_cnt")

        is_vacation = d.pop("is_vacation")

        user_streak_at_date = cls(
            date=date,
            inbox_task_cnt=inbox_task_cnt,
            habit_inbox_task_cnt=habit_inbox_task_cnt,
            is_vacation=is_vacation,
        )

        user_streak_at_date.additional_properties = d
        return user_streak_at_date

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
