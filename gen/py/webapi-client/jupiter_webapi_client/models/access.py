from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.access_state import AccessState
from ..types import UNSET, Unset

T = TypeVar("T", bound="Access")


@_attrs_define
class Access:
    """Where a user or an instance stands with its license.

    A license grants everything, and the one everybody starts with lasts 30 days:
    there are no plans and no limits.

        Attributes:
            state (AccessState): Where a user or an instance stands with its license.
            ends_at (None | str | Unset):
            seats (int | None | Unset):
            licensee_name (None | str | Unset):
            license_ref_id (None | str | Unset):
    """

    state: AccessState
    ends_at: None | str | Unset = UNSET
    seats: int | None | Unset = UNSET
    licensee_name: None | str | Unset = UNSET
    license_ref_id: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        state = self.state.value

        ends_at: None | str | Unset
        if isinstance(self.ends_at, Unset):
            ends_at = UNSET
        else:
            ends_at = self.ends_at

        seats: int | None | Unset
        if isinstance(self.seats, Unset):
            seats = UNSET
        else:
            seats = self.seats

        licensee_name: None | str | Unset
        if isinstance(self.licensee_name, Unset):
            licensee_name = UNSET
        else:
            licensee_name = self.licensee_name

        license_ref_id: None | str | Unset
        if isinstance(self.license_ref_id, Unset):
            license_ref_id = UNSET
        else:
            license_ref_id = self.license_ref_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
            }
        )
        if ends_at is not UNSET:
            field_dict["ends_at"] = ends_at
        if seats is not UNSET:
            field_dict["seats"] = seats
        if licensee_name is not UNSET:
            field_dict["licensee_name"] = licensee_name
        if license_ref_id is not UNSET:
            field_dict["license_ref_id"] = license_ref_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        state = AccessState(d.pop("state"))

        def _parse_ends_at(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        ends_at = _parse_ends_at(d.pop("ends_at", UNSET))

        def _parse_seats(data: object) -> int | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(int | None | Unset, data)

        seats = _parse_seats(d.pop("seats", UNSET))

        def _parse_licensee_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        licensee_name = _parse_licensee_name(d.pop("licensee_name", UNSET))

        def _parse_license_ref_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        license_ref_id = _parse_license_ref_id(d.pop("license_ref_id", UNSET))

        access = cls(
            state=state,
            ends_at=ends_at,
            seats=seats,
            licensee_name=licensee_name,
            license_ref_id=license_ref_id,
        )

        access.additional_properties = d
        return access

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
