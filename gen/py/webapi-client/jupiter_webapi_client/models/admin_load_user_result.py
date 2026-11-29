from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.admin_user_details import AdminUserDetails


T = TypeVar("T", bound="AdminLoadUserResult")


@_attrs_define
class AdminLoadUserResult:
    """Admin load user result.

    Attributes:
        user (AdminUserDetails): What an admin sees about one user: the summary and a little more.
    """

    user: AdminUserDetails
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        user = self.user.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "user": user,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_user_details import AdminUserDetails  # noqa: PLC0415

        d = dict(src_dict)
        user = AdminUserDetails.from_dict(d.pop("user"))

        admin_load_user_result = cls(
            user=user,
        )

        admin_load_user_result.additional_properties = d
        return admin_load_user_result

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
