from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.price_lookup_key import PriceLookupKey

T = TypeVar("T", bound="CreateCheckoutSessionArgs")


@_attrs_define
class CreateCheckoutSessionArgs:
    """Create checkout session args.

    Attributes:
        price_lookup_key (PriceLookupKey): A price of the catalog, by the lookup key it has in Stripe.

            The prices are managed in Terraform (infra/stripe/main.tf), and always
            referred to by lookup key, never by Stripe's id for them. The amounts and
            intervals are there too. What is added here is what the rest of the code
            needs to know of a price: which way it sells, how often it bills, and the
            seats and grace of the licenses it buys.
        success_url (str): A system URL that may point at localhost.
        cancel_url (str): A system URL that may point at localhost.
        portal_return_url (str): A system URL that may point at localhost.
    """

    price_lookup_key: PriceLookupKey
    success_url: str
    cancel_url: str
    portal_return_url: str
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        price_lookup_key = self.price_lookup_key.value

        success_url = self.success_url

        cancel_url = self.cancel_url

        portal_return_url = self.portal_return_url

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "price_lookup_key": price_lookup_key,
                "success_url": success_url,
                "cancel_url": cancel_url,
                "portal_return_url": portal_return_url,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        price_lookup_key = PriceLookupKey(d.pop("price_lookup_key"))

        success_url = d.pop("success_url")

        cancel_url = d.pop("cancel_url")

        portal_return_url = d.pop("portal_return_url")

        create_checkout_session_args = cls(
            price_lookup_key=price_lookup_key,
            success_url=success_url,
            cancel_url=cancel_url,
            portal_return_url=portal_return_url,
        )

        create_checkout_session_args.additional_properties = d
        return create_checkout_session_args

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
