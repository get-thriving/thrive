from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.invite_status import InviteStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="InitLoadUserInviteResult")


@_attrs_define
class InitLoadUserInviteResult:
    """Init load user invite use case result.

    Attributes:
        status (InviteStatus): Where an invite is in its life.
        email_address (str): An email address.
        invited_by_name (str): The user name for a user of jupiter.
        invited_by_email_address (str): An email address.
        note (None | str | Unset):
    """

    status: InviteStatus
    email_address: str
    invited_by_name: str
    invited_by_email_address: str
    note: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        status = self.status.value

        email_address = self.email_address

        invited_by_name = self.invited_by_name

        invited_by_email_address = self.invited_by_email_address

        note: None | str | Unset
        if isinstance(self.note, Unset):
            note = UNSET
        else:
            note = self.note

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "status": status,
                "email_address": email_address,
                "invited_by_name": invited_by_name,
                "invited_by_email_address": invited_by_email_address,
            }
        )
        if note is not UNSET:
            field_dict["note"] = note

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        status = InviteStatus(d.pop("status"))

        email_address = d.pop("email_address")

        invited_by_name = d.pop("invited_by_name")

        invited_by_email_address = d.pop("invited_by_email_address")

        def _parse_note(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        note = _parse_note(d.pop("note", UNSET))

        init_load_user_invite_result = cls(
            status=status,
            email_address=email_address,
            invited_by_name=invited_by_name,
            invited_by_email_address=invited_by_email_address,
            note=note,
        )

        init_load_user_invite_result.additional_properties = d
        return init_load_user_invite_result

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
