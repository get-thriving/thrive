from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.recurring_task_gen_params import RecurringTaskGenParams


T = TypeVar("T", bound="ChoreSyncedState")


@_attrs_define
class ChoreSyncedState:
    """The fields of a chore that its inbox tasks are made from, as last synced.

    Exactly what the gen copies onto the tasks: the name, whether it is key and
    the gen params. The rest only says whether a task is made at all (its dates,
    whether it is a must do, whether it is suspended) or is not copied onto the
    tasks (its scheduling params, its life plan), so a change to them leaves the
    chore in sync.

        Attributes:
            name (str): The chore name.
            is_key (bool):
            gen_params (RecurringTaskGenParams): Parameters for metric collection.
            synced_time (str): A timestamp in the application.
    """

    name: str
    is_key: bool
    gen_params: RecurringTaskGenParams
    synced_time: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        name = self.name

        is_key = self.is_key

        gen_params = self.gen_params.to_dict()

        synced_time = self.synced_time

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "is_key": is_key,
                "gen_params": gen_params,
                "synced_time": synced_time,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.recurring_task_gen_params import RecurringTaskGenParams  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        is_key = d.pop("is_key")

        gen_params = RecurringTaskGenParams.from_dict(d.pop("gen_params"))

        synced_time = d.pop("synced_time")

        chore_synced_state = cls(
            name=name,
            is_key=is_key,
            gen_params=gen_params,
            synced_time=synced_time,
        )

        chore_synced_state.additional_properties = d
        return chore_synced_state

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
