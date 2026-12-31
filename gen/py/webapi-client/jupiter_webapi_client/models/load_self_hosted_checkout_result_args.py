from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

T = TypeVar("T", bound="LoadSelfHostedCheckoutResultArgs")


@_attrs_define
class LoadSelfHostedCheckoutResultArgs:
    """Load self-hosted checkout result args.

    Attributes:
        checkout_session_id (str): The id of a Checkout session in Stripe, like `cs_test_123`.
    """

    checkout_session_id: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        checkout_session_id = self.checkout_session_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "checkout_session_id": checkout_session_id,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        checkout_session_id = d.pop("checkout_session_id")

        load_self_hosted_checkout_result_args = cls(
            checkout_session_id=checkout_session_id,
        )

        load_self_hosted_checkout_result_args.additional_properties = d
        return load_self_hosted_checkout_result_args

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
