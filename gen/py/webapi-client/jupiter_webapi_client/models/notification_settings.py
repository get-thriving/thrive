from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="NotificationSettings")


@_attrs_define
class NotificationSettings:
    """Which nudges a user gets, and when on the clock of where they live.

    It is the same for all of their devices. Whether a device gets any at all is for
    each device to say (`DeviceNotificationSettings`).

        Attributes:
            ref_id (str): A generic entity id.
            version (int):
            archived (bool):
            created_time (str): A timestamp in the application.
            last_modified_time (str): A timestamp in the application.
            user_ref_id (str):
            wants_habits_of_the_day (bool):
            wants_streak_last_call (bool):
            habits_of_the_day_time (str): The time in hh:mm format.
            streak_last_call_time (str): The time in hh:mm format.
            archival_reason (None | str | Unset):
            archived_time (None | str | Unset):
    """

    ref_id: str
    version: int
    archived: bool
    created_time: str
    last_modified_time: str
    user_ref_id: str
    wants_habits_of_the_day: bool
    wants_streak_last_call: bool
    habits_of_the_day_time: str
    streak_last_call_time: str
    archival_reason: None | str | Unset = UNSET
    archived_time: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref_id = self.ref_id

        version = self.version

        archived = self.archived

        created_time = self.created_time

        last_modified_time = self.last_modified_time

        user_ref_id = self.user_ref_id

        wants_habits_of_the_day = self.wants_habits_of_the_day

        wants_streak_last_call = self.wants_streak_last_call

        habits_of_the_day_time = self.habits_of_the_day_time

        streak_last_call_time = self.streak_last_call_time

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
                "user_ref_id": user_ref_id,
                "wants_habits_of_the_day": wants_habits_of_the_day,
                "wants_streak_last_call": wants_streak_last_call,
                "habits_of_the_day_time": habits_of_the_day_time,
                "streak_last_call_time": streak_last_call_time,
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

        user_ref_id = d.pop("user_ref_id")

        wants_habits_of_the_day = d.pop("wants_habits_of_the_day")

        wants_streak_last_call = d.pop("wants_streak_last_call")

        habits_of_the_day_time = d.pop("habits_of_the_day_time")

        streak_last_call_time = d.pop("streak_last_call_time")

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

        notification_settings = cls(
            ref_id=ref_id,
            version=version,
            archived=archived,
            created_time=created_time,
            last_modified_time=last_modified_time,
            user_ref_id=user_ref_id,
            wants_habits_of_the_day=wants_habits_of_the_day,
            wants_streak_last_call=wants_streak_last_call,
            habits_of_the_day_time=habits_of_the_day_time,
            streak_last_call_time=streak_last_call_time,
            archival_reason=archival_reason,
            archived_time=archived_time,
        )

        notification_settings.additional_properties = d
        return notification_settings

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
