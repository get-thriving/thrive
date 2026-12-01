from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.stripe_event_type import StripeEventType
from ..types import UNSET, Unset

T = TypeVar("T", bound="HandleStripeEventArgs")


@_attrs_define
class HandleStripeEventArgs:
    """Args for handling an event of Stripe.

    Attributes:
        event_id (str): The id of an event in Stripe, like `evt_123`. Stripe may deliver the same one twice.
        event_type (StripeEventType): The type of an event in Stripe that commerce acts on.

            Stripe has many more types, and adds them over time, but the webhook endpoint
            in infra/terraform.tf asks for exactly these (a test keeps the two together),
            and a delivery of any other type is ignored.
        subscription_id (None | str | Unset):
        invoice_id (None | str | Unset):
    """

    event_id: str
    event_type: StripeEventType
    subscription_id: None | str | Unset = UNSET
    invoice_id: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        event_id = self.event_id

        event_type = self.event_type.value

        subscription_id: None | str | Unset
        if isinstance(self.subscription_id, Unset):
            subscription_id = UNSET
        else:
            subscription_id = self.subscription_id

        invoice_id: None | str | Unset
        if isinstance(self.invoice_id, Unset):
            invoice_id = UNSET
        else:
            invoice_id = self.invoice_id

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "event_id": event_id,
                "event_type": event_type,
            }
        )
        if subscription_id is not UNSET:
            field_dict["subscription_id"] = subscription_id
        if invoice_id is not UNSET:
            field_dict["invoice_id"] = invoice_id

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        event_id = d.pop("event_id")

        event_type = StripeEventType(d.pop("event_type"))

        def _parse_subscription_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        subscription_id = _parse_subscription_id(d.pop("subscription_id", UNSET))

        def _parse_invoice_id(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        invoice_id = _parse_invoice_id(d.pop("invoice_id", UNSET))

        handle_stripe_event_args = cls(
            event_id=event_id,
            event_type=event_type,
            subscription_id=subscription_id,
            invoice_id=invoice_id,
        )

        handle_stripe_event_args.additional_properties = d
        return handle_stripe_event_args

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
