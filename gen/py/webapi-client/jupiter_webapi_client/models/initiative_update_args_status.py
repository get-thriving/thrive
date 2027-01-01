from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.initiative_status import InitiativeStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="InitiativeUpdateArgsStatus")


@_attrs_define
class InitiativeUpdateArgsStatus:
    """
    Attributes:
        should_change (bool):
        value (InitiativeStatus | Unset): The status of an initiative, which only its user changes.
    """

    should_change: bool
    value: InitiativeStatus | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        should_change = self.should_change

        value: str | Unset = UNSET
        if not isinstance(self.value, Unset):
            value = self.value.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "should_change": should_change,
            }
        )
        if value is not UNSET:
            field_dict["value"] = value

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        should_change = d.pop("should_change")

        _value = d.pop("value", UNSET)
        value: InitiativeStatus | Unset
        if isinstance(_value, Unset):
            value = UNSET
        else:
            value = InitiativeStatus(_value)

        initiative_update_args_status = cls(
            should_change=should_change,
            value=value,
        )

        initiative_update_args_status.additional_properties = d
        return initiative_update_args_status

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
