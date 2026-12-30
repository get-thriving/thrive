from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.notification_kind import NotificationKind
from ..types import UNSET, Unset

T = TypeVar("T", bound="DeviceNotificationSettings")


@_attrs_define
class DeviceNotificationSettings:
    """Which nudges a device gets, and where they are sent to.

    A device has none until its user turns notifications on there.

        Attributes:
            created_time (str): A timestamp in the application.
            last_modified_time (str): A timestamp in the application.
            device_ref_id (str):
            user_ref_id (str): A generic entity id.
            kinds (list[NotificationKind]):
            push_address (None | str | Unset):
    """

    created_time: str
    last_modified_time: str
    device_ref_id: str
    user_ref_id: str
    kinds: list[NotificationKind]
    push_address: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        created_time = self.created_time

        last_modified_time = self.last_modified_time

        device_ref_id = self.device_ref_id

        user_ref_id = self.user_ref_id

        kinds = []
        for kinds_item_data in self.kinds:
            kinds_item = kinds_item_data.value
            kinds.append(kinds_item)

        push_address: None | str | Unset
        if isinstance(self.push_address, Unset):
            push_address = UNSET
        else:
            push_address = self.push_address

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "created_time": created_time,
                "last_modified_time": last_modified_time,
                "device_ref_id": device_ref_id,
                "user_ref_id": user_ref_id,
                "kinds": kinds,
            }
        )
        if push_address is not UNSET:
            field_dict["push_address"] = push_address

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        created_time = d.pop("created_time")

        last_modified_time = d.pop("last_modified_time")

        device_ref_id = d.pop("device_ref_id")

        user_ref_id = d.pop("user_ref_id")

        kinds = []
        _kinds = d.pop("kinds")
        for kinds_item_data in _kinds:
            kinds_item = NotificationKind(kinds_item_data)

            kinds.append(kinds_item)

        def _parse_push_address(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        push_address = _parse_push_address(d.pop("push_address", UNSET))

        device_notification_settings = cls(
            created_time=created_time,
            last_modified_time=last_modified_time,
            device_ref_id=device_ref_id,
            user_ref_id=user_ref_id,
            kinds=kinds,
            push_address=push_address,
        )

        device_notification_settings.additional_properties = d
        return device_notification_settings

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
