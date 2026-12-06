from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..types import UNSET, Unset

T = TypeVar("T", bound="LicenseFile")


@_attrs_define
class LicenseFile:
    """A `.thrive-license` file: the signed token as text, and what to call it.

    It is what the store hands over on the success page, and what the license
    emails attach. The name carries the day the license runs to, so that the files
    of successive renewals don't overwrite one another.

        Attributes:
            file_name (str):
            text (str): A signed license, as a JWT in its compact form.

                This is also the content of a `.thrive-license` file. It says nothing
                about whether the signature is good: only `VerifiedLicense.from_license_text`
                does.
            ends_at (str): A timestamp in the application.
            licensee_name (None | str | Unset):
    """

    file_name: str
    text: str
    ends_at: str
    licensee_name: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        file_name = self.file_name

        text = self.text

        ends_at = self.ends_at

        licensee_name: None | str | Unset
        if isinstance(self.licensee_name, Unset):
            licensee_name = UNSET
        else:
            licensee_name = self.licensee_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "file_name": file_name,
                "text": text,
                "ends_at": ends_at,
            }
        )
        if licensee_name is not UNSET:
            field_dict["licensee_name"] = licensee_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        file_name = d.pop("file_name")

        text = d.pop("text")

        ends_at = d.pop("ends_at")

        def _parse_licensee_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        licensee_name = _parse_licensee_name(d.pop("licensee_name", UNSET))

        license_file = cls(
            file_name=file_name,
            text=text,
            ends_at=ends_at,
            licensee_name=licensee_name,
        )

        license_file.additional_properties = d
        return license_file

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
