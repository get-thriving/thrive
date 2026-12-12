from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.invoice_summary import InvoiceSummary
    from ..models.subscription_summary import SubscriptionSummary


T = TypeVar("T", bound="SubscriptionLoadResult")


@_attrs_define
class SubscriptionLoadResult:
    """Subscription load result.

    Attributes:
        subscription (SubscriptionSummary): What a customer sees about a subscription: what it is for and where it
            stands.
        invoices (list[InvoiceSummary]):
    """

    subscription: SubscriptionSummary
    invoices: list[InvoiceSummary]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        subscription = self.subscription.to_dict()

        invoices = []
        for invoices_item_data in self.invoices:
            invoices_item = invoices_item_data.to_dict()
            invoices.append(invoices_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "subscription": subscription,
                "invoices": invoices,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.invoice_summary import InvoiceSummary  # noqa: PLC0415
        from ..models.subscription_summary import SubscriptionSummary  # noqa: PLC0415

        d = dict(src_dict)
        subscription = SubscriptionSummary.from_dict(d.pop("subscription"))

        invoices = []
        _invoices = d.pop("invoices")
        for invoices_item_data in _invoices:
            invoices_item = InvoiceSummary.from_dict(invoices_item_data)

            invoices.append(invoices_item)

        subscription_load_result = cls(
            subscription=subscription,
            invoices=invoices,
        )

        subscription_load_result.additional_properties = d
        return subscription_load_result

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
