from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.license_summary import LicenseSummary


T = TypeVar("T", bound="AdminLoadLicenseResult")


@_attrs_define
class AdminLoadLicenseResult:
    """Admin load license result.

    Attributes:
        license_ (LicenseSummary): What an admin sees about a license, with where it is in its life.

            The token is left out: nobody needs to see it, and it is not to be handed
            around.
    """

    license_: LicenseSummary
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        license_ = self.license_.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "license": license_,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.license_summary import LicenseSummary  # noqa: PLC0415

        d = dict(src_dict)
        license_ = LicenseSummary.from_dict(d.pop("license"))

        admin_load_license_result = cls(
            license_=license_,
        )

        admin_load_license_result.additional_properties = d
        return admin_load_license_result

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
