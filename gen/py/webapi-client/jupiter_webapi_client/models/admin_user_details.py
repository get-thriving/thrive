from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.user_auth_method import UserAuthMethod

if TYPE_CHECKING:
    from ..models.admin_user_details_feature_flags import AdminUserDetailsFeatureFlags
    from ..models.admin_user_summary import AdminUserSummary


T = TypeVar("T", bound="AdminUserDetails")


@_attrs_define
class AdminUserDetails:
    """What an admin sees about one user: the summary and a little more.

    Attributes:
        summary (AdminUserSummary): What an admin sees about a user in a list.

            Made for the admin, so that a field added to the user is never shown to an
            admin by accident.
        timezone (str): A timezone in this domain.
        verified (bool):
        linked_auth_methods (list[UserAuthMethod]):
        feature_flags (AdminUserDetailsFeatureFlags):
        workspace_name (str): The workspace name.
    """

    summary: AdminUserSummary
    timezone: str
    verified: bool
    linked_auth_methods: list[UserAuthMethod]
    feature_flags: AdminUserDetailsFeatureFlags
    workspace_name: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        summary = self.summary.to_dict()

        timezone = self.timezone

        verified = self.verified

        linked_auth_methods = []
        for linked_auth_methods_item_data in self.linked_auth_methods:
            linked_auth_methods_item = linked_auth_methods_item_data.value
            linked_auth_methods.append(linked_auth_methods_item)

        feature_flags = self.feature_flags.to_dict()

        workspace_name = self.workspace_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "summary": summary,
                "timezone": timezone,
                "verified": verified,
                "linked_auth_methods": linked_auth_methods,
                "feature_flags": feature_flags,
                "workspace_name": workspace_name,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.admin_user_details_feature_flags import AdminUserDetailsFeatureFlags  # noqa: PLC0415
        from ..models.admin_user_summary import AdminUserSummary  # noqa: PLC0415

        d = dict(src_dict)
        summary = AdminUserSummary.from_dict(d.pop("summary"))

        timezone = d.pop("timezone")

        verified = d.pop("verified")

        linked_auth_methods = []
        _linked_auth_methods = d.pop("linked_auth_methods")
        for linked_auth_methods_item_data in _linked_auth_methods:
            linked_auth_methods_item = UserAuthMethod(linked_auth_methods_item_data)

            linked_auth_methods.append(linked_auth_methods_item)

        feature_flags = AdminUserDetailsFeatureFlags.from_dict(d.pop("feature_flags"))

        workspace_name = d.pop("workspace_name")

        admin_user_details = cls(
            summary=summary,
            timezone=timezone,
            verified=verified,
            linked_auth_methods=linked_auth_methods,
            feature_flags=feature_flags,
            workspace_name=workspace_name,
        )

        admin_user_details.additional_properties = d
        return admin_user_details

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
