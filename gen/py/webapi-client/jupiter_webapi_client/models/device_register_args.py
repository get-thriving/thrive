from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.app_distribution import AppDistribution
from ..models.app_platform import AppPlatform
from ..models.app_shell import AppShell
from ..types import UNSET, Unset

T = TypeVar("T", bound="DeviceRegisterArgs")


@_attrs_define
class DeviceRegisterArgs:
    """DeviceRegister args.

    Attributes:
        device_id (str): The id a device goes by, which tells the devices of one user apart.

            It is a label and never a credential: it means something only next to a user who
            is logged in, and knowing one gives nothing (ADR 0031).
        default_name (str): The name of a device.
        app_shell (AppShell): A shell that wraps a given app.
        app_platform (AppPlatform): The platform on which the app is running.
        app_distribution (AppDistribution): The distribution channel of the app.
        app_version (str): The version of the app.
        previous_device_id (None | str | Unset):
    """

    device_id: str
    default_name: str
    app_shell: AppShell
    app_platform: AppPlatform
    app_distribution: AppDistribution
    app_version: str
    previous_device_id: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        device_id = self.device_id

        default_name = self.default_name

        app_shell = self.app_shell.value

        app_platform = self.app_platform.value

        app_distribution = self.app_distribution.value

        app_version = self.app_version

        previous_device_id: None | str | Unset
        if isinstance(self.previous_device_id, Unset):
            previous_device_id = UNSET
        else:
            previous_device_id = self.previous_device_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "device_id": device_id,
                "default_name": default_name,
                "app_shell": app_shell,
                "app_platform": app_platform,
                "app_distribution": app_distribution,
                "app_version": app_version,
            }
        )
        if previous_device_id is not UNSET:
            field_dict["previous_device_id"] = previous_device_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        device_id = d.pop("device_id")

        default_name = d.pop("default_name")

        app_shell = AppShell(d.pop("app_shell"))

        app_platform = AppPlatform(d.pop("app_platform"))

        app_distribution = AppDistribution(d.pop("app_distribution"))

        app_version = d.pop("app_version")

        def _parse_previous_device_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        previous_device_id = _parse_previous_device_id(d.pop("previous_device_id", UNSET))

        device_register_args = cls(
            device_id=device_id,
            default_name=default_name,
            app_shell=app_shell,
            app_platform=app_platform,
            app_distribution=app_distribution,
            app_version=app_version,
            previous_device_id=previous_device_id,
        )

        device_register_args.additional_properties = d
        return device_register_args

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
