from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Any, TypeVar

from attrs import define as _attrs_define
from attrs import field as _attrs_field

from ..models.notification_kind import NotificationKind
from ..models.notification_outcome import NotificationOutcome

if TYPE_CHECKING:
    from ..models.notification_delivery import NotificationDelivery


T = TypeVar("T", bound="NotificationLogEntry")


@_attrs_define
class NotificationLogEntry:
    """What was decided about a nudge, for a user on a day of theirs.

    There is one for each kind and day, whatever was decided, and it is what keeps a
    nudge from being sent twice (ADR 0032).

        Attributes:
            created_time (str): A timestamp in the application.
            last_modified_time (str): A timestamp in the application.
            user_ref_id (str):
            kind (NotificationKind): What a nudge is about, each sent at a time of its own (ADR 0032).
            date (str): A date or possibly a datetime for the application.
            outcome (NotificationOutcome): What was decided about a nudge.
            deliveries (list[NotificationDelivery]):
    """

    created_time: str
    last_modified_time: str
    user_ref_id: str
    kind: NotificationKind
    date: str
    outcome: NotificationOutcome
    deliveries: list[NotificationDelivery]
    additional_properties: dict[str, Any] = _attrs_field(init=False, factory=dict)

    def to_dict(self) -> dict[str, Any]:
        created_time = self.created_time

        last_modified_time = self.last_modified_time

        user_ref_id = self.user_ref_id

        kind = self.kind.value

        date = self.date

        outcome = self.outcome.value

        deliveries = []
        for deliveries_item_data in self.deliveries:
            deliveries_item = deliveries_item_data.to_dict()
            deliveries.append(deliveries_item)

        field_dict: dict[str, Any] = {}
        field_dict.update(self.additional_properties)
        field_dict.update(
            {
                "created_time": created_time,
                "last_modified_time": last_modified_time,
                "user_ref_id": user_ref_id,
                "kind": kind,
                "date": date,
                "outcome": outcome,
                "deliveries": deliveries,
            }
        )

        return field_dict

    @classmethod
    def from_dict(cls: type[T], src_dict: Mapping[str, Any]) -> T:
        from ..models.notification_delivery import NotificationDelivery  # noqa: PLC0415

        d = dict(src_dict)
        created_time = d.pop("created_time")

        last_modified_time = d.pop("last_modified_time")

        user_ref_id = d.pop("user_ref_id")

        kind = NotificationKind(d.pop("kind"))

        date = d.pop("date")

        outcome = NotificationOutcome(d.pop("outcome"))

        deliveries = []
        _deliveries = d.pop("deliveries")
        for deliveries_item_data in _deliveries:
            deliveries_item = NotificationDelivery.from_dict(deliveries_item_data)

            deliveries.append(deliveries_item)

        notification_log_entry = cls(
            created_time=created_time,
            last_modified_time=last_modified_time,
            user_ref_id=user_ref_id,
            kind=kind,
            date=date,
            outcome=outcome,
            deliveries=deliveries,
        )

        notification_log_entry.additional_properties = d
        return notification_log_entry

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
