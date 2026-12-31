from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="InitLoadUserInviteArgs")


@_attrs_define
class InitLoadUserInviteArgs:
    """Init load user invite use case arguments.

    Attributes:
        invite_external_id (str): A random GUID, which is what makes the link of an invite hard to guess.
    """

    invite_external_id: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        invite_external_id = self.invite_external_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "invite_external_id": invite_external_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        invite_external_id = d.pop("invite_external_id")

        init_load_user_invite_args = cls(
            invite_external_id=invite_external_id,
        )

        init_load_user_invite_args.additional_properties = d
        return init_load_user_invite_args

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
