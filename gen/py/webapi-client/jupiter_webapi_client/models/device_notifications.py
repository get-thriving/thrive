from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.notification_kind import NotificationKind

T = TypeVar("T", bound="DeviceNotifications")


@_attrs_define
class DeviceNotifications:
    """Which nudges a device gets, as its user sees it: without where they are sent.

    Attributes:
        device_ref_id (str): A generic entity id.
        kinds (list[NotificationKind]):
        is_connected (bool):
    """

    device_ref_id: str
    kinds: list[NotificationKind]
    is_connected: bool
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        device_ref_id = self.device_ref_id

        kinds = []
        for kinds_item_data in self.kinds:
            kinds_item = kinds_item_data.value
            kinds.append(kinds_item)

        is_connected = self.is_connected

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "device_ref_id": device_ref_id,
                "kinds": kinds,
                "is_connected": is_connected,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        device_ref_id = d.pop("device_ref_id")

        kinds = []
        _kinds = d.pop("kinds")
        for kinds_item_data in _kinds:
            kinds_item = NotificationKind(kinds_item_data)

            kinds.append(kinds_item)

        is_connected = d.pop("is_connected")

        device_notifications = cls(
            device_ref_id=device_ref_id,
            kinds=kinds,
            is_connected=is_connected,
        )

        device_notifications.additional_properties = d
        return device_notifications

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
