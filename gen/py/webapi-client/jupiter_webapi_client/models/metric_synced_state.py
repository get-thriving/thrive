from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.recurring_task_gen_params import RecurringTaskGenParams


T = TypeVar("T", bound="MetricSyncedState")


@_attrs_define
class MetricSyncedState:
    """The fields of a metric that its collection tasks are made from, as last synced.

    Exactly what the gen copies onto the tasks: the name and the collection
    params, whose absence means it has no tasks. The rest (its icon, direction,
    unit, scheduling params) is not copied onto them, so a change to it leaves
    the metric in sync.

        Attributes:
            name (str): THe metric name.
            synced_time (str): A timestamp in the application.
            collection_params (None | RecurringTaskGenParams | Unset):
    """

    name: str
    synced_time: str
    collection_params: None | RecurringTaskGenParams | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.recurring_task_gen_params import RecurringTaskGenParams  # noqa: PLC0415

        name = self.name

        synced_time = self.synced_time

        collection_params: dict[str, Any] | None | Unset
        if isinstance(self.collection_params, Unset):
            collection_params = UNSET
        elif isinstance(self.collection_params, RecurringTaskGenParams):
            collection_params = self.collection_params.to_dict()
        else:
            collection_params = self.collection_params

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "name": name,
                "synced_time": synced_time,
            }
        )
        if collection_params is not UNSET:
            field_dict["collection_params"] = collection_params

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.recurring_task_gen_params import RecurringTaskGenParams  # noqa: PLC0415

        d = dict(src_dict)
        name = d.pop("name")

        synced_time = d.pop("synced_time")

        def _parse_collection_params(data: object) -> None | RecurringTaskGenParams | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                collection_params_type_0 = RecurringTaskGenParams.from_dict(data)

                return collection_params_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(None | RecurringTaskGenParams | Unset, data)

        collection_params = _parse_collection_params(d.pop("collection_params", UNSET))

        metric_synced_state = cls(
            name=name,
            synced_time=synced_time,
            collection_params=collection_params,
        )

        metric_synced_state.additional_properties = d
        return metric_synced_state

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
