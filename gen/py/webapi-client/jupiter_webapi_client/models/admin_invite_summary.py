from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.invite_status import InviteStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="AdminInviteSummary")


@_attrs_define
class AdminInviteSummary:
    """What an admin sees about an invite, with where it is in its life.

    Attributes:
        ref_id (str): A generic entity id.
        external_id (str): A random GUID, which is what makes the link of an invite hard to guess.
        email_address (str): An email address.
        status (InviteStatus): Where an invite is in its life.
        created_time (str): A timestamp in the application.
        expires_time (str): A timestamp in the application.
        note (None | str | Unset):
    """

    ref_id: str
    external_id: str
    email_address: str
    status: InviteStatus
    created_time: str
    expires_time: str
    note: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref_id = self.ref_id

        external_id = self.external_id

        email_address = self.email_address

        status = self.status.value

        created_time = self.created_time

        expires_time = self.expires_time

        note: None | str | Unset
        if isinstance(self.note, Unset):
            note = UNSET
        else:
            note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref_id": ref_id,
                "external_id": external_id,
                "email_address": email_address,
                "status": status,
                "created_time": created_time,
                "expires_time": expires_time,
            }
        )
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ref_id = d.pop("ref_id")

        external_id = d.pop("external_id")

        email_address = d.pop("email_address")

        status = InviteStatus(d.pop("status"))

        created_time = d.pop("created_time")

        expires_time = d.pop("expires_time")

        def _parse_note(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        note = _parse_note(d.pop("note", UNSET))

        admin_invite_summary = cls(
            ref_id=ref_id,
            external_id=external_id,
            email_address=email_address,
            status=status,
            created_time=created_time,
            expires_time=expires_time,
            note=note,
        )

        admin_invite_summary.additional_properties = d
        return admin_invite_summary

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
