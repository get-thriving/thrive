from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="NotificationsReconnectArgs")


@_attrs_define
class NotificationsReconnectArgs:
    """NotificationsReconnect args.

    Attributes:
        device_id (str): The id a device goes by, which tells the devices of one user apart.

            It is a label and never a credential: it means something only next to a user who
            is logged in, and knowing one gives nothing (ADR 0031).
        push_address (str): Where a device gets its pushes: a channel, and what it needs to reach the device.

            It is written as the channel and then what the browser or the phone gave, such as
            `web-push {...}` or `apple 0a1b...`. It is masked in the mutation records and to
            clients, who only ever give us one.
    """

    device_id: str
    push_address: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        device_id = self.device_id

        push_address = self.push_address

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "device_id": device_id,
                "push_address": push_address,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        device_id = d.pop("device_id")

        push_address = d.pop("push_address")

        notifications_reconnect_args = cls(
            device_id=device_id,
            push_address=push_address,
        )

        notifications_reconnect_args.additional_properties = d
        return notifications_reconnect_args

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
