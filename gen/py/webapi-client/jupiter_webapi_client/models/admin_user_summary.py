from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.user_auth_method import UserAuthMethod
from ..models.user_role import UserRole

T = TypeVar("T", bound="AdminUserSummary")


@_attrs_define
class AdminUserSummary:
    """What an admin sees about a user in a list.

    Made for the admin, so that a field added to the user is never shown to an
    admin by accident.

        Attributes:
            ref_id (str): A generic entity id.
            name (str): The user name for a user of jupiter.
            email_address (str): An email address.
            role (UserRole): The role of a user on a deployment.

                Different from the category, which marks app store review accounts. The
                role says what a user may do, and is checked through the annotation on a use
                case. On hosted deployments it grants nothing.
            auth_sign_up_method (UserAuthMethod): The auth method for a user.
            created_time (str): A timestamp in the application.
    """

    ref_id: str
    name: str
    email_address: str
    role: UserRole
    auth_sign_up_method: UserAuthMethod
    created_time: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref_id = self.ref_id

        name = self.name

        email_address = self.email_address

        role = self.role.value

        auth_sign_up_method = self.auth_sign_up_method.value

        created_time = self.created_time

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref_id": ref_id,
                "name": name,
                "email_address": email_address,
                "role": role,
                "auth_sign_up_method": auth_sign_up_method,
                "created_time": created_time,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ref_id = d.pop("ref_id")

        name = d.pop("name")

        email_address = d.pop("email_address")

        role = UserRole(d.pop("role"))

        auth_sign_up_method = UserAuthMethod(d.pop("auth_sign_up_method"))

        created_time = d.pop("created_time")

        admin_user_summary = cls(
            ref_id=ref_id,
            name=name,
            email_address=email_address,
            role=role,
            auth_sign_up_method=auth_sign_up_method,
            created_time=created_time,
        )

        admin_user_summary.additional_properties = d
        return admin_user_summary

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
