from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.user_auth_method import UserAuthMethod
from ..models.user_category import UserCategory
from ..models.user_role import UserRole
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.user_feature_flags import UserFeatureFlags


T = TypeVar("T", bound="User")


@_attrs_define
class User:
    """A user of jupiter.

    Attributes:
        ref_id (str): A generic entity id.
        version (int):
        archived (bool):
        created_time (str): A timestamp in the application.
        last_modified_time (str): A timestamp in the application.
        category (UserCategory): The category of user.
        role (UserRole): The role of a user on a deployment.

            Different from the category, which marks app store review accounts. The
            role says what a user may do, and is checked through the annotation on a use
            case. On hosted deployments it grants nothing.
        email_address (str): An email address.
        name (str): The user name for a user of jupiter.
        timezone (str): A timezone in this domain.
        feature_flags (UserFeatureFlags):
        auth_sign_up_method (UserAuthMethod): The auth method for a user.
        verified (bool):
        archival_reason (None | str | Unset):
        archived_time (None | str | Unset):
        avatar_image_ref_id (None | str | Unset):
    """

    ref_id: str
    version: int
    archived: bool
    created_time: str
    last_modified_time: str
    category: UserCategory
    role: UserRole
    email_address: str
    name: str
    timezone: str
    feature_flags: UserFeatureFlags
    auth_sign_up_method: UserAuthMethod
    verified: bool
    archival_reason: None | str | Unset = UNSET
    archived_time: None | str | Unset = UNSET
    avatar_image_ref_id: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref_id = self.ref_id

        version = self.version

        archived = self.archived

        created_time = self.created_time

        last_modified_time = self.last_modified_time

        category = self.category.value

        role = self.role.value

        email_address = self.email_address

        name = self.name

        timezone = self.timezone

        feature_flags = self.feature_flags.to_dict()

        auth_sign_up_method = self.auth_sign_up_method.value

        verified = self.verified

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

        avatar_image_ref_id: None | str | Unset
        if isinstance(self.avatar_image_ref_id, Unset):
            avatar_image_ref_id = UNSET
        else:
            avatar_image_ref_id = self.avatar_image_ref_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref_id": ref_id,
                "version": version,
                "archived": archived,
                "created_time": created_time,
                "last_modified_time": last_modified_time,
                "category": category,
                "role": role,
                "email_address": email_address,
                "name": name,
                "timezone": timezone,
                "feature_flags": feature_flags,
                "auth_sign_up_method": auth_sign_up_method,
                "verified": verified,
            }
        )
        if archival_reason is not UNSET:
            field_dict["archival_reason"] = archival_reason
        if archived_time is not UNSET:
            field_dict["archived_time"] = archived_time
        if avatar_image_ref_id is not UNSET:
            field_dict["avatar_image_ref_id"] = avatar_image_ref_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.user_feature_flags import UserFeatureFlags  # noqa: PLC0415

        d = dict(src_dict)
        ref_id = d.pop("ref_id")

        version = d.pop("version")

        archived = d.pop("archived")

        created_time = d.pop("created_time")

        last_modified_time = d.pop("last_modified_time")

        category = UserCategory(d.pop("category"))

        role = UserRole(d.pop("role"))

        email_address = d.pop("email_address")

        name = d.pop("name")

        timezone = d.pop("timezone")

        feature_flags = UserFeatureFlags.from_dict(d.pop("feature_flags"))

        auth_sign_up_method = UserAuthMethod(d.pop("auth_sign_up_method"))

        verified = d.pop("verified")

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

        def _parse_avatar_image_ref_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        avatar_image_ref_id = _parse_avatar_image_ref_id(d.pop("avatar_image_ref_id", UNSET))

        user = cls(
            ref_id=ref_id,
            version=version,
            archived=archived,
            created_time=created_time,
            last_modified_time=last_modified_time,
            category=category,
            role=role,
            email_address=email_address,
            name=name,
            timezone=timezone,
            feature_flags=feature_flags,
            auth_sign_up_method=auth_sign_up_method,
            verified=verified,
            archival_reason=archival_reason,
            archived_time=archived_time,
            avatar_image_ref_id=avatar_image_ref_id,
        )

        user.additional_properties = d
        return user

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
