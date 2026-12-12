from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="IssueManualLicenseArgs")


@_attrs_define
class IssueManualLicenseArgs:
    """Issue manual license args.

    Attributes:
        seats (int): How many users a license covers. A hosted license has one.
        duration_days (int): The days a license made by hand lasts, from when it is made.
        grace_days (int): The days a license keeps working after its end, while a renewal is sorted.
        licensee_name (None | str | Unset):
        licensee_email (None | str | Unset):
    """

    seats: int
    duration_days: int
    grace_days: int
    licensee_name: None | str | Unset = UNSET
    licensee_email: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        seats = self.seats

        duration_days = self.duration_days

        grace_days = self.grace_days

        licensee_name: None | str | Unset
        if isinstance(self.licensee_name, Unset):
            licensee_name = UNSET
        else:
            licensee_name = self.licensee_name

        licensee_email: None | str | Unset
        if isinstance(self.licensee_email, Unset):
            licensee_email = UNSET
        else:
            licensee_email = self.licensee_email

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "seats": seats,
                "duration_days": duration_days,
                "grace_days": grace_days,
            }
        )
        if licensee_name is not UNSET:
            field_dict["licensee_name"] = licensee_name
        if licensee_email is not UNSET:
            field_dict["licensee_email"] = licensee_email

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        seats = d.pop("seats")

        duration_days = d.pop("duration_days")

        grace_days = d.pop("grace_days")

        def _parse_licensee_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        licensee_name = _parse_licensee_name(d.pop("licensee_name", UNSET))

        def _parse_licensee_email(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        licensee_email = _parse_licensee_email(d.pop("licensee_email", UNSET))

        issue_manual_license_args = cls(
            seats=seats,
            duration_days=duration_days,
            grace_days=grace_days,
            licensee_name=licensee_name,
            licensee_email=licensee_email,
        )

        issue_manual_license_args.additional_properties = d
        return issue_manual_license_args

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
