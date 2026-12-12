from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.access import Access
    from ..models.license_summary import LicenseSummary


T = TypeVar("T", bound="UploadLicenseResult")


@_attrs_define
class UploadLicenseResult:
    """Upload license result.

    Attributes:
        new_license (LicenseSummary): What an admin sees about a license, with where it is in its life.

            The token is left out: nobody needs to see it, and it is not to be handed
            around.
        access (Access): Where a user or an instance stands with its license.

            A license grants everything, and the one everybody starts with lasts 30 days:
            there are no plans and no limits.
    """

    new_license: LicenseSummary
    access: Access
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        new_license = self.new_license.to_dict()

        access = self.access.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "new_license": new_license,
                "access": access,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.access import Access  # noqa: PLC0415
        from ..models.license_summary import LicenseSummary  # noqa: PLC0415

        d = dict(src_dict)
        new_license = LicenseSummary.from_dict(d.pop("new_license"))

        access = Access.from_dict(d.pop("access"))

        upload_license_result = cls(
            new_license=new_license,
            access=access,
        )

        upload_license_result.additional_properties = d
        return upload_license_result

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
