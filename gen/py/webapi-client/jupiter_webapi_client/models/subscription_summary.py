from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.license_channel import LicenseChannel
from ..models.price_lookup_key import PriceLookupKey
from ..models.subscription_status import SubscriptionStatus
from ..types import UNSET, Unset

T = TypeVar("T", bound="SubscriptionSummary")


@_attrs_define
class SubscriptionSummary:
    """What a customer sees about a subscription: what it is for and where it stands.

    Attributes:
        ref_id (str): A generic entity id.
        stripe_subscription_id (str): The id of a subscription in Stripe, like `sub_123`.
        channel (LicenseChannel): Which way a license was sold.
        price_lookup_key (PriceLookupKey): A price of the catalog, by the lookup key it has in Stripe.

            The prices are managed in Terraform (infra/stripe/main.tf), and always
            referred to by lookup key, never by Stripe's id for them. The amounts and
            intervals are there too. What is added here is what the rest of the code
            needs to know of a price: which way it sells, how often it bills, and the
            seats and grace of the licenses it buys.
        status (SubscriptionStatus): The status of a subscription, as Stripe says it (its `status` field).
        current_period_end (str): A timestamp in the application.
        cancel_at_period_end (bool):
        last_synced_at (str): A timestamp in the application.
        licensee_name (None | str | Unset):
    """

    ref_id: str
    stripe_subscription_id: str
    channel: LicenseChannel
    price_lookup_key: PriceLookupKey
    status: SubscriptionStatus
    current_period_end: str
    cancel_at_period_end: bool
    last_synced_at: str
    licensee_name: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref_id = self.ref_id

        stripe_subscription_id = self.stripe_subscription_id

        channel = self.channel.value

        price_lookup_key = self.price_lookup_key.value

        status = self.status.value

        current_period_end = self.current_period_end

        cancel_at_period_end = self.cancel_at_period_end

        last_synced_at = self.last_synced_at

        licensee_name: None | str | Unset
        if isinstance(self.licensee_name, Unset):
            licensee_name = UNSET
        else:
            licensee_name = self.licensee_name

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref_id": ref_id,
                "stripe_subscription_id": stripe_subscription_id,
                "channel": channel,
                "price_lookup_key": price_lookup_key,
                "status": status,
                "current_period_end": current_period_end,
                "cancel_at_period_end": cancel_at_period_end,
                "last_synced_at": last_synced_at,
            }
        )
        if licensee_name is not UNSET:
            field_dict["licensee_name"] = licensee_name

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ref_id = d.pop("ref_id")

        stripe_subscription_id = d.pop("stripe_subscription_id")

        channel = LicenseChannel(d.pop("channel"))

        price_lookup_key = PriceLookupKey(d.pop("price_lookup_key"))

        status = SubscriptionStatus(d.pop("status"))

        current_period_end = d.pop("current_period_end")

        cancel_at_period_end = d.pop("cancel_at_period_end")

        last_synced_at = d.pop("last_synced_at")

        def _parse_licensee_name(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        licensee_name = _parse_licensee_name(d.pop("licensee_name", UNSET))

        subscription_summary = cls(
            ref_id=ref_id,
            stripe_subscription_id=stripe_subscription_id,
            channel=channel,
            price_lookup_key=price_lookup_key,
            status=status,
            current_period_end=current_period_end,
            cancel_at_period_end=cancel_at_period_end,
            last_synced_at=last_synced_at,
            licensee_name=licensee_name,
        )

        subscription_summary.additional_properties = d
        return subscription_summary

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
