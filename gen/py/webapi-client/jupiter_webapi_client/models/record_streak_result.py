from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.user_streak_overview import UserStreakOverview


T = TypeVar("T", bound="RecordStreakResult")


@_attrs_define
class RecordStreakResult:
    """The result of recording a task in the streaks of a user.

    Attributes:
        has_new_any_task_day (bool):
        has_new_any_habit_day (bool):
        streak_overview (UserStreakOverview): An overview of the streaks of a user.
    """

    has_new_any_task_day: bool
    has_new_any_habit_day: bool
    streak_overview: UserStreakOverview
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        has_new_any_task_day = self.has_new_any_task_day

        has_new_any_habit_day = self.has_new_any_habit_day

        streak_overview = self.streak_overview.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "has_new_any_task_day": has_new_any_task_day,
                "has_new_any_habit_day": has_new_any_habit_day,
                "streak_overview": streak_overview,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.user_streak_overview import UserStreakOverview  # noqa: PLC0415

        d = dict(src_dict)
        has_new_any_task_day = d.pop("has_new_any_task_day")

        has_new_any_habit_day = d.pop("has_new_any_habit_day")

        streak_overview = UserStreakOverview.from_dict(d.pop("streak_overview"))

        record_streak_result = cls(
            has_new_any_task_day=has_new_any_task_day,
            has_new_any_habit_day=has_new_any_habit_day,
            streak_overview=streak_overview,
        )

        record_streak_result.additional_properties = d
        return record_streak_result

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
