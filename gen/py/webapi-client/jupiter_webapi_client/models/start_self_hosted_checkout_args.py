from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="StartSelfHostedCheckoutArgs")


@_attrs_define
class StartSelfHostedCheckoutArgs:
    """Start self-hosted checkout args.

    Attributes:
        licensee_name (str): The name a license is made out to, shown in the app.
        success_url (str): A system URL that may point at localhost.
        cancel_url (str): A system URL that may point at localhost.
    """

    licensee_name: str
    success_url: str
    cancel_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        licensee_name = self.licensee_name

        success_url = self.success_url

        cancel_url = self.cancel_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "licensee_name": licensee_name,
                "success_url": success_url,
                "cancel_url": cancel_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        licensee_name = d.pop("licensee_name")

        success_url = d.pop("success_url")

        cancel_url = d.pop("cancel_url")

        start_self_hosted_checkout_args = cls(
            licensee_name=licensee_name,
            success_url=success_url,
            cancel_url=cancel_url,
        )

        start_self_hosted_checkout_args.additional_properties = d
        return start_self_hosted_checkout_args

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
