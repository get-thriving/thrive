from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="Invite")


@_attrs_define
class Invite:
    """An invite to sign up on an instance, for one email address.

    It sits under the admin domain of the admin who sent it, which is who it
    was sent by. It is not in any workspace: it belongs to the instance, and
    any of its admins deals with it. Revoking one archives it.

        Attributes:
            ref_id (str): A generic entity id.
            version (int):
            archived (bool):
            created_time (str): A timestamp in the application.
            last_modified_time (str): A timestamp in the application.
            name (str): The name for an entity which acts as both name and unique identifier.
            admin_domain_ref_id (str):
            external_id (str): A random GUID, which is what makes the link of an invite hard to guess.
            email_address (str): An email address.
            expires_time (str): A timestamp in the application.
            archival_reason (None | str | Unset):
            archived_time (None | str | Unset):
            note (None | str | Unset):
            used_by_user_ref_id (None | str | Unset):
    """

    ref_id: str
    version: int
    archived: bool
    created_time: str
    last_modified_time: str
    name: str
    admin_domain_ref_id: str
    external_id: str
    email_address: str
    expires_time: str
    archival_reason: None | str | Unset = UNSET
    archived_time: None | str | Unset = UNSET
    note: None | str | Unset = UNSET
    used_by_user_ref_id: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref_id = self.ref_id

        version = self.version

        archived = self.archived

        created_time = self.created_time

        last_modified_time = self.last_modified_time

        name = self.name

        admin_domain_ref_id = self.admin_domain_ref_id

        external_id = self.external_id

        email_address = self.email_address

        expires_time = self.expires_time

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

        note: None | str | Unset
        if isinstance(self.note, Unset):
            note = UNSET
        else:
            note = self.note

        used_by_user_ref_id: None | str | Unset
        if isinstance(self.used_by_user_ref_id, Unset):
            used_by_user_ref_id = UNSET
        else:
            used_by_user_ref_id = self.used_by_user_ref_id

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
                "admin_domain_ref_id": admin_domain_ref_id,
                "external_id": external_id,
                "email_address": email_address,
                "expires_time": expires_time,
            }
        )
        if archival_reason is not UNSET:
            field_dict["archival_reason"] = archival_reason
        if archived_time is not UNSET:
            field_dict["archived_time"] = archived_time
        if note is not UNSET:
            field_dict["note"] = note
        if used_by_user_ref_id is not UNSET:
            field_dict["used_by_user_ref_id"] = used_by_user_ref_id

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

        admin_domain_ref_id = d.pop("admin_domain_ref_id")

        external_id = d.pop("external_id")

        email_address = d.pop("email_address")

        expires_time = d.pop("expires_time")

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

        def _parse_note(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        note = _parse_note(d.pop("note", UNSET))

        def _parse_used_by_user_ref_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        used_by_user_ref_id = _parse_used_by_user_ref_id(d.pop("used_by_user_ref_id", UNSET))

        invite = cls(
            ref_id=ref_id,
            version=version,
            archived=archived,
            created_time=created_time,
            last_modified_time=last_modified_time,
            name=name,
            admin_domain_ref_id=admin_domain_ref_id,
            external_id=external_id,
            email_address=email_address,
            expires_time=expires_time,
            archival_reason=archival_reason,
            archived_time=archived_time,
            note=note,
            used_by_user_ref_id=used_by_user_ref_id,
        )

        invite.additional_properties = d
        return invite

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
