from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="InitCreateUserInviteArgs")


@_attrs_define
class InitCreateUserInviteArgs:
    """Init create user from an invite use case arguments.

    Attributes:
        invite_external_id (str): A random GUID, which is what makes the link of an invite hard to guess.
        user_email_address (str): An email address.
        user_name (str): The user name for a user of jupiter.
        auth_password (str): A new password in plain text, as received from a user.
        auth_password_repeat (str): A new password in plain text, as received from a user.
    """

    invite_external_id: str
    user_email_address: str
    user_name: str
    auth_password: str
    auth_password_repeat: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        invite_external_id = self.invite_external_id

        user_email_address = self.user_email_address

        user_name = self.user_name

        auth_password = self.auth_password

        auth_password_repeat = self.auth_password_repeat

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "invite_external_id": invite_external_id,
                "user_email_address": user_email_address,
                "user_name": user_name,
                "auth_password": auth_password,
                "auth_password_repeat": auth_password_repeat,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        invite_external_id = d.pop("invite_external_id")

        user_email_address = d.pop("user_email_address")

        user_name = d.pop("user_name")

        auth_password = d.pop("auth_password")

        auth_password_repeat = d.pop("auth_password_repeat")

        init_create_user_invite_args = cls(
            invite_external_id=invite_external_id,
            user_email_address=user_email_address,
            user_name=user_name,
            auth_password=auth_password,
            auth_password_repeat=auth_password_repeat,
        )

        init_create_user_invite_args.additional_properties = d
        return init_create_user_invite_args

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
