from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.access import Access
    from ..models.license_summary import LicenseSummary


T = TypeVar("T", bound="AdminLoadLicenseInfoResult")


@_attrs_define
class AdminLoadLicenseInfoResult:
    """Admin load license info result.

    Attributes:
        access (Access): Where a user or an instance stands with its license.

            A license grants everything, and the one everybody starts with lasts 30 days:
            there are no plans and no limits.
        licenses (list[LicenseSummary]):
        seats_used (int):
        current (LicenseSummary | None | Unset):
    """

    access: Access
    licenses: list[LicenseSummary]
    seats_used: int
    current: LicenseSummary | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.license_summary import LicenseSummary  # noqa: PLC0415

        access = self.access.to_dict()

        licenses = []
        for licenses_item_data in self.licenses:
            licenses_item = licenses_item_data.to_dict()
            licenses.append(licenses_item)

        seats_used = self.seats_used

        current: dict[str, Any] | None | Unset
        if isinstance(self.current, Unset):
            current = UNSET
        elif isinstance(self.current, LicenseSummary):
            current = self.current.to_dict()
        else:
            current = self.current

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "access": access,
                "licenses": licenses,
                "seats_used": seats_used,
            }
        )
        if current is not UNSET:
            field_dict["current"] = current

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.access import Access  # noqa: PLC0415
        from ..models.license_summary import LicenseSummary  # noqa: PLC0415

        d = dict(src_dict)
        access = Access.from_dict(d.pop("access"))

        licenses = []
        _licenses = d.pop("licenses")
        for licenses_item_data in _licenses:
            licenses_item = LicenseSummary.from_dict(licenses_item_data)

            licenses.append(licenses_item)

        seats_used = d.pop("seats_used")

        def _parse_current(data: object) -> LicenseSummary | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                current_type_0 = LicenseSummary.from_dict(data)

                return current_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(LicenseSummary | None | Unset, data)

        current = _parse_current(d.pop("current", UNSET))

        admin_load_license_info_result = cls(
            access=access,
            licenses=licenses,
            seats_used=seats_used,
            current=current,
        )

        admin_load_license_info_result.additional_properties = d
        return admin_load_license_info_result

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
