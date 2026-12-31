from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="StreakRun")


@_attrs_define
class StreakRun:
    """A run of days in a row on which something was done.

    Paused days inside of it neither end it nor add to it, so it can span more
    days than it counts.

        Attributes:
            days (int):
            start_date (str): A date or possibly a datetime for the application.
            end_date (str): A date or possibly a datetime for the application.
    """

    days: int
    start_date: str
    end_date: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        days = self.days

        start_date = self.start_date

        end_date = self.end_date

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "days": days,
                "start_date": start_date,
                "end_date": end_date,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        days = d.pop("days")

        start_date = d.pop("start_date")

        end_date = d.pop("end_date")

        streak_run = cls(
            days=days,
            start_date=start_date,
            end_date=end_date,
        )

        streak_run.additional_properties = d
        return streak_run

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
