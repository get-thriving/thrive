from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="StreakDay")


@_attrs_define
class StreakDay:
    """The inbox tasks a user marked done on a day, in their time zone.

    It keeps the tasks, and not just that there were some, so that reopening one
    of two leaves the day counted.

        Attributes:
            created_time (str): A timestamp in the application.
            last_modified_time (str): A timestamp in the application.
            score_log_ref_id (str):
            date (str): A date or possibly a datetime for the application.
            inbox_task_ref_ids (list[str]):
            habit_inbox_task_ref_ids (list[str]):
    """

    created_time: str
    last_modified_time: str
    score_log_ref_id: str
    date: str
    inbox_task_ref_ids: list[str]
    habit_inbox_task_ref_ids: list[str]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        created_time = self.created_time

        last_modified_time = self.last_modified_time

        score_log_ref_id = self.score_log_ref_id

        date = self.date

        inbox_task_ref_ids = self.inbox_task_ref_ids

        habit_inbox_task_ref_ids = self.habit_inbox_task_ref_ids

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "created_time": created_time,
                "last_modified_time": last_modified_time,
                "score_log_ref_id": score_log_ref_id,
                "date": date,
                "inbox_task_ref_ids": inbox_task_ref_ids,
                "habit_inbox_task_ref_ids": habit_inbox_task_ref_ids,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        created_time = d.pop("created_time")

        last_modified_time = d.pop("last_modified_time")

        score_log_ref_id = d.pop("score_log_ref_id")

        date = d.pop("date")

        inbox_task_ref_ids = cast(list[str], d.pop("inbox_task_ref_ids"))

        habit_inbox_task_ref_ids = cast(list[str], d.pop("habit_inbox_task_ref_ids"))

        streak_day = cls(
            created_time=created_time,
            last_modified_time=last_modified_time,
            score_log_ref_id=score_log_ref_id,
            date=date,
            inbox_task_ref_ids=inbox_task_ref_ids,
            habit_inbox_task_ref_ids=habit_inbox_task_ref_ids,
        )

        streak_day.additional_properties = d
        return streak_day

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
