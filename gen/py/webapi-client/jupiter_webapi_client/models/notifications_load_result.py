from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.push_channel import PushChannel
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.device_notifications import DeviceNotifications
    from ..models.notification_settings import NotificationSettings


T = TypeVar("T", bound="NotificationsLoadResult")


@_attrs_define
class NotificationsLoadResult:
    """NotificationsLoad result.

    Attributes:
        notification_settings (NotificationSettings): Which nudges a user gets, and when on the clock of where they
            live.

            It is the same for all of their devices. Whether a device gets any at all is for
            each device to say (`DeviceNotificationSettings`).
        devices (list[DeviceNotifications]):
        channels (list[PushChannel]):
        web_push_public_key (None | str | Unset):
    """

    notification_settings: NotificationSettings
    devices: list[DeviceNotifications]
    channels: list[PushChannel]
    web_push_public_key: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        notification_settings = self.notification_settings.to_dict()

        devices = []
        for devices_item_data in self.devices:
            devices_item = devices_item_data.to_dict()
            devices.append(devices_item)

        channels = []
        for channels_item_data in self.channels:
            channels_item = channels_item_data.value
            channels.append(channels_item)

        web_push_public_key: None | str | Unset
        if isinstance(self.web_push_public_key, Unset):
            web_push_public_key = UNSET
        else:
            web_push_public_key = self.web_push_public_key

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "notification_settings": notification_settings,
                "devices": devices,
                "channels": channels,
            }
        )
        if web_push_public_key is not UNSET:
            field_dict["web_push_public_key"] = web_push_public_key

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.device_notifications import DeviceNotifications  # noqa: PLC0415
        from ..models.notification_settings import NotificationSettings  # noqa: PLC0415

        d = dict(src_dict)
        notification_settings = NotificationSettings.from_dict(d.pop("notification_settings"))

        devices = []
        _devices = d.pop("devices")
        for devices_item_data in _devices:
            devices_item = DeviceNotifications.from_dict(devices_item_data)

            devices.append(devices_item)

        channels = []
        _channels = d.pop("channels")
        for channels_item_data in _channels:
            channels_item = PushChannel(channels_item_data)

            channels.append(channels_item)

        def _parse_web_push_public_key(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        web_push_public_key = _parse_web_push_public_key(d.pop("web_push_public_key", UNSET))

        notifications_load_result = cls(
            notification_settings=notification_settings,
            devices=devices,
            channels=channels,
            web_push_public_key=web_push_public_key,
        )

        notifications_load_result.additional_properties = d
        return notifications_load_result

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
