from __future__ import annotations

from collections.abc import Mapping
from typing import Any, TypeVar, cast

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.license_channel import LicenseChannel
from ..types import UNSET, Unset

T = TypeVar("T", bound="InvoiceSummary")


@_attrs_define
class InvoiceSummary:
    """What a customer sees about an invoice: the period it paid for.

    It is made from the license issued for the invoice, which is the record of
    what was paid for. The license itself, the token, is left out.

        Attributes:
            ref_id (str): A generic entity id.
            subscription_ref_id (str): A generic entity id.
            stripe_invoice_id (str): The id of an invoice in Stripe, like `in_123`.
            channel (LicenseChannel): Which way a license was sold.
            seats (int): How many users a license covers. A hosted license has one.
            starts_at (str): A timestamp in the application.
            ends_at (str): A timestamp in the application.
            issued_time (str): A timestamp in the application.
            revoked_at (None | str | Unset):
    """

    ref_id: str
    subscription_ref_id: str
    stripe_invoice_id: str
    channel: LicenseChannel
    seats: int
    starts_at: str
    ends_at: str
    issued_time: str
    revoked_at: None | str | Unset = UNSET
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        ref_id = self.ref_id

        subscription_ref_id = self.subscription_ref_id

        stripe_invoice_id = self.stripe_invoice_id

        channel = self.channel.value

        seats = self.seats

        starts_at = self.starts_at

        ends_at = self.ends_at

        issued_time = self.issued_time

        revoked_at: None | str | Unset
        if isinstance(self.revoked_at, Unset):
            revoked_at = UNSET
        else:
            revoked_at = self.revoked_at

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "ref_id": ref_id,
                "subscription_ref_id": subscription_ref_id,
                "stripe_invoice_id": stripe_invoice_id,
                "channel": channel,
                "seats": seats,
                "starts_at": starts_at,
                "ends_at": ends_at,
                "issued_time": issued_time,
            }
        )
        if revoked_at is not UNSET:
            field_dict["revoked_at"] = revoked_at

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        d = dict(src_dict)
        ref_id = d.pop("ref_id")

        subscription_ref_id = d.pop("subscription_ref_id")

        stripe_invoice_id = d.pop("stripe_invoice_id")

        channel = LicenseChannel(d.pop("channel"))

        seats = d.pop("seats")

        starts_at = d.pop("starts_at")

        ends_at = d.pop("ends_at")

        issued_time = d.pop("issued_time")

        def _parse_revoked_at(data: object) -> None | str | Unset:
            if data is None:
                return data
            if isinstance(data, Unset):
                return data
            return cast(None | str | Unset, data)

        revoked_at = _parse_revoked_at(d.pop("revoked_at", UNSET))

        invoice_summary = cls(
            ref_id=ref_id,
            subscription_ref_id=subscription_ref_id,
            stripe_invoice_id=stripe_invoice_id,
            channel=channel,
            seats=seats,
            starts_at=starts_at,
            ends_at=ends_at,
            issued_time=issued_time,
            revoked_at=revoked_at,
        )

        invoice_summary.additional_properties = d
        return invoice_summary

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
