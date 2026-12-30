from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.notification_delivery_status import NotificationDeliveryStatus

T = TypeVar("T", bound="NotificationDelivery")


@_attrs_define
class NotificationDelivery:
    """What came of a nudge on one device.

    Attributes:
        device_ref_id (str): A generic entity id.
        status (NotificationDeliveryStatus): How far a nudge got with a device.
    """

    device_ref_id: str
    status: NotificationDeliveryStatus
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        device_ref_id = self.device_ref_id

        status = self.status.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "device_ref_id": device_ref_id,
                "status": status,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        device_ref_id = d.pop("device_ref_id")

        status = NotificationDeliveryStatus(d.pop("status"))

        notification_delivery = cls(
            device_ref_id=device_ref_id,
            status=status,
        )

        notification_delivery.additional_properties = d
        return notification_delivery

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
