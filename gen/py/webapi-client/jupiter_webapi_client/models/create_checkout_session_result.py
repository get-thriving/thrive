from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.checkout_destination import CheckoutDestination

T = TypeVar("T", bound="CreateCheckoutSessionResult")


@_attrs_define
class CreateCheckoutSessionResult:
    """Create checkout session result.

    Attributes:
        destination (CheckoutDestination): Where a person who wants to subscribe is sent.
        url (str): A URL in this domain.
    """

    destination: CheckoutDestination
    url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        destination = self.destination.value

        url = self.url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "destination": destination,
                "url": url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        destination = CheckoutDestination(d.pop("destination"))

        url = d.pop("url")

        create_checkout_session_result = cls(
            destination=destination,
            url=url,
        )

        create_checkout_session_result.additional_properties = d
        return create_checkout_session_result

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
