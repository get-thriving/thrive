from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.occasion_kind import OccasionKind

T = TypeVar("T", bound="OccasionSyncedState")


@_attrs_define
class OccasionSyncedState:
    """The fields of an occasion that its tasks and blocks are made from.

    Its name, kind and date, as last synced. Its scheduling params are not
    copied onto them, so a change to them leaves the occasion in sync.

        Attributes:
            name (str): The name of an occasion.
            kind (OccasionKind): The kind of an occasion.
            date (str): The birthday of a person.
            synced_time (str): A timestamp in the application.
    """

    name: str
    kind: OccasionKind
    date: str
    synced_time: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        kind = self.kind.value

        date = self.date

        synced_time = self.synced_time

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "kind": kind,
                "date": date,
                "synced_time": synced_time,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        name = d.pop("name")

        kind = OccasionKind(d.pop("kind"))

        date = d.pop("date")

        synced_time = d.pop("synced_time")

        occasion_synced_state = cls(
            name=name,
            kind=kind,
            date=date,
            synced_time=synced_time,
        )

        occasion_synced_state.additional_properties = d
        return occasion_synced_state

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
