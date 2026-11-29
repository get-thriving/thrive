from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_invite_summary import AdminInviteSummary


T = TypeVar("T", bound="AdminCreateInviteResult")


@_attrs_define
class AdminCreateInviteResult:
    """Admin create invite result.

    Attributes:
        new_invite (AdminInviteSummary): What an admin sees about an invite, with where it is in its life.
    """

    new_invite: AdminInviteSummary
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        new_invite = self.new_invite.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "new_invite": new_invite,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_invite_summary import AdminInviteSummary  # noqa: PLC0415

        d = dict(src_dict)
        new_invite = AdminInviteSummary.from_dict(d.pop("new_invite"))

        admin_create_invite_result = cls(
            new_invite=new_invite,
        )

        admin_create_invite_result.additional_properties = d
        return admin_create_invite_result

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
