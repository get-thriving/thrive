from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.stripe_webhook_outcome import StripeWebhookOutcome

T = TypeVar("T", bound="ReceiveStripeWebhookResult")


@_attrs_define
class ReceiveStripeWebhookResult:
    """Result of receiving a delivery of Stripe's webhook.

    Attributes:
        outcome (StripeWebhookOutcome): What came of a delivery of Stripe's webhook whose signature was good.
    """

    outcome: StripeWebhookOutcome
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        outcome = self.outcome.value

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "outcome": outcome,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        outcome = StripeWebhookOutcome(d.pop("outcome"))

        receive_stripe_webhook_result = cls(
            outcome=outcome,
        )

        receive_stripe_webhook_result.additional_properties = d
        return receive_stripe_webhook_result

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
