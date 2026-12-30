from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.app_distribution import AppDistribution
from ..models.app_platform import AppPlatform
from ..models.app_shell import AppShell
from ..types import UNSET, Unset

T = TypeVar("T", bound="Device")


@_attrs_define
class Device:
    """A device a user uses Thrive on: one browser, or one install of an app.

    The same browser is a device for each user who logs in from it (ADR 0031).

        Attributes:
            ref_id (str): A generic entity id.
            version (int):
            archived (bool):
            created_time (str): A timestamp in the application.
            last_modified_time (str): A timestamp in the application.
            name (str): The name of a device.
            user_ref_id (str):
            has_chosen_name (bool):
            device_id (str): The id a device goes by, which tells the devices of one user apart.

                It is a label and never a credential: it means something only next to a user who
                is logged in, and knowing one gives nothing (ADR 0031).
            app_shell (AppShell): A shell that wraps a given app.
            app_platform (AppPlatform): The platform on which the app is running.
            app_distribution (AppDistribution): The distribution channel of the app.
            app_version (str): The version of the app.
            last_seen_on (str): A date or possibly a datetime for the application.
            archival_reason (None | str | Unset):
            archived_time (None | str | Unset):
    """

    ref_id: str
    version: int
    archived: bool
    created_time: str
    last_modified_time: str
    name: str
    user_ref_id: str
    has_chosen_name: bool
    device_id: str
    app_shell: AppShell
    app_platform: AppPlatform
    app_distribution: AppDistribution
    app_version: str
    last_seen_on: str
    archival_reason: None | str | Unset = UNSET
    archived_time: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref_id = self.ref_id

        version = self.version

        archived = self.archived

        created_time = self.created_time

        last_modified_time = self.last_modified_time

        name = self.name

        user_ref_id = self.user_ref_id

        has_chosen_name = self.has_chosen_name

        device_id = self.device_id

        app_shell = self.app_shell.value

        app_platform = self.app_platform.value

        app_distribution = self.app_distribution.value

        app_version = self.app_version

        last_seen_on = self.last_seen_on

        archival_reason: None | str | Unset
        if isinstance(self.archival_reason, Unset):
            archival_reason = UNSET
        else:
            archival_reason = self.archival_reason

        archived_time: None | str | Unset
        if isinstance(self.archived_time, Unset):
            archived_time = UNSET
        else:
            archived_time = self.archived_time

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref_id": ref_id,
                "version": version,
                "archived": archived,
                "created_time": created_time,
                "last_modified_time": last_modified_time,
                "name": name,
                "user_ref_id": user_ref_id,
                "has_chosen_name": has_chosen_name,
                "device_id": device_id,
                "app_shell": app_shell,
                "app_platform": app_platform,
                "app_distribution": app_distribution,
                "app_version": app_version,
                "last_seen_on": last_seen_on,
            }
        )
        if archival_reason is not UNSET:
            field_dict["archival_reason"] = archival_reason
        if archived_time is not UNSET:
            field_dict["archived_time"] = archived_time

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ref_id = d.pop("ref_id")

        version = d.pop("version")

        archived = d.pop("archived")

        created_time = d.pop("created_time")

        last_modified_time = d.pop("last_modified_time")

        name = d.pop("name")

        user_ref_id = d.pop("user_ref_id")

        has_chosen_name = d.pop("has_chosen_name")

        device_id = d.pop("device_id")

        app_shell = AppShell(d.pop("app_shell"))

        app_platform = AppPlatform(d.pop("app_platform"))

        app_distribution = AppDistribution(d.pop("app_distribution"))

        app_version = d.pop("app_version")

        last_seen_on = d.pop("last_seen_on")

        def _parse_archival_reason(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        archival_reason = _parse_archival_reason(d.pop("archival_reason", UNSET))

        def _parse_archived_time(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        archived_time = _parse_archived_time(d.pop("archived_time", UNSET))

        device = cls(
            ref_id=ref_id,
            version=version,
            archived=archived,
            created_time=created_time,
            last_modified_time=last_modified_time,
            name=name,
            user_ref_id=user_ref_id,
            has_chosen_name=has_chosen_name,
            device_id=device_id,
            app_shell=app_shell,
            app_platform=app_platform,
            app_distribution=app_distribution,
            app_version=app_version,
            last_seen_on=last_seen_on,
            archival_reason=archival_reason,
            archived_time=archived_time,
        )

        device.additional_properties = d
        return device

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
