from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="NotificationsSwitchDeviceArgs")


@_attrs_define
class NotificationsSwitchDeviceArgs:
    """NotificationsSwitchDevice args.

    Attributes:
        device_ref_id (str): A generic entity id.
        is_on (bool):
    """

    device_ref_id: str
    is_on: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        device_ref_id = self.device_ref_id

        is_on = self.is_on

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "device_ref_id": device_ref_id,
                "is_on": is_on,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        device_ref_id = d.pop("device_ref_id")

        is_on = d.pop("is_on")

        notifications_switch_device_args = cls(
            device_ref_id=device_ref_id,
            is_on=is_on,
        )

        notifications_switch_device_args.additional_properties = d
        return notifications_switch_device_args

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
