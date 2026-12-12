from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

if TYPE_CHECKING:
    from ..models.invoice_summary import InvoiceSummary
    from ..models.subscription_summary import SubscriptionSummary


T = TypeVar("T", bound="InvoiceLoadResult")


@_attrs_define
class InvoiceLoadResult:
    """Invoice load result.

    Attributes:
        invoice (InvoiceSummary): What a customer sees about an invoice: the period it paid for.

            It is made from the license issued for the invoice, which is the record of
            what was paid for. The license itself, the token, is left out.
        subscription (SubscriptionSummary): What a customer sees about a subscription: what it is for and where it
            stands.
    """

    invoice: InvoiceSummary
    subscription: SubscriptionSummary
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        invoice = self.invoice.to_dict()

        subscription = self.subscription.to_dict()

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "invoice": invoice,
                "subscription": subscription,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.invoice_summary import InvoiceSummary  # noqa: PLC0415
        from ..models.subscription_summary import SubscriptionSummary  # noqa: PLC0415

        d = dict(src_dict)
        invoice = InvoiceSummary.from_dict(d.pop("invoice"))

        subscription = SubscriptionSummary.from_dict(d.pop("subscription"))

        invoice_load_result = cls(
            invoice=invoice,
            subscription=subscription,
        )

        invoice_load_result.additional_properties = d
        return invoice_load_result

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
