from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.initiative_checkpoint_state import InitiativeCheckpointState
from ..types import UNSET, Unset

T = TypeVar("T", bound="InitiativeCheckpointProgress")


@_attrs_define
class InitiativeCheckpointProgress:
    """How one checkpoint went: what was wanted by when, and what there was.

    Attributes:
        value (float):
        date (str): A date or possibly a datetime for the application.
        state (InitiativeCheckpointState): How one checkpoint went.
        actual (float | None | Unset):
    """

    value: float
    date: str
    state: InitiativeCheckpointState
    actual: float | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        value = self.value

        date = self.date

        state = self.state.value

        actual: float | None | Unset
        if isinstance(self.actual, Unset):
            actual = UNSET
        else:
            actual = self.actual

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "value": value,
                "date": date,
                "state": state,
            }
        )
        if actual is not UNSET:
            field_dict["actual"] = actual

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        value = d.pop("value")

        date = d.pop("date")

        state = InitiativeCheckpointState(d.pop("state"))

        def _parse_actual(data: object) -> float | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(float | None | Unset, data)

        actual = _parse_actual(d.pop("actual", UNSET))

        initiative_checkpoint_progress = cls(
            value=value,
            date=date,
            state=state,
            actual=actual,
        )

        initiative_checkpoint_progress.additional_properties = d
        return initiative_checkpoint_progress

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
