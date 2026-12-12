from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.self_hosted_checkout_state import SelfHostedCheckoutState
from ..types import UNSET, Unset

if TYPE_CHECKING:
    from ..models.license_file import LicenseFile


T = TypeVar("T", bound="LoadSelfHostedCheckoutResultResult")


@_attrs_define
class LoadSelfHostedCheckoutResultResult:
    """Load self-hosted checkout result result.

    Attributes:
        state (SelfHostedCheckoutState): Where someone's purchase of a self-hosted license stands.
        license_file (LicenseFile | None | Unset):
    """

    state: SelfHostedCheckoutState
    license_file: LicenseFile | None | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        from ..models.license_file import LicenseFile  # noqa: PLC0415

        state = self.state.value

        license_file: dict[str, Any] | None | Unset
        if isinstance(self.license_file, Unset):
            license_file = UNSET
        elif isinstance(self.license_file, LicenseFile):
            license_file = self.license_file.to_dict()
        else:
            license_file = self.license_file

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "state": state,
            }
        )
        if license_file is not UNSET:
            field_dict["license_file"] = license_file

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.license_file import LicenseFile  # noqa: PLC0415

        d = dict(src_dict)
        state = SelfHostedCheckoutState(d.pop("state"))

        def _parse_license_file(data: object) -> LicenseFile | None | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            try:
                if not isinstance(data, dict):
                    raise TypeError()
                license_file_type_0 = LicenseFile.from_dict(data)

                return license_file_type_0
            except (TypeError, ValueError, AttributeError, KeyError):
                pass
            return cast(LicenseFile | None | Unset, data)

        license_file = _parse_license_file(d.pop("license_file", UNSET))

        load_self_hosted_checkout_result_result = cls(
            state=state,
            license_file=license_file,
        )

        load_self_hosted_checkout_result_result.additional_properties = d
        return load_self_hosted_checkout_result_result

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
