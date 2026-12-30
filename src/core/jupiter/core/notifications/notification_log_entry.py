"""What was decided about a nudge, for a user on a day."""

import abc
from collections.abc import Iterable
from typing import Final

from jupiter.core.notifications.notification_delivery import NotificationDelivery
from jupiter.core.notifications.notification_delivery_status import (
    NotificationDeliveryStatus,
)
from jupiter.core.notifications.notification_kind import NotificationKind
from jupiter.core.notifications.notification_outcome import NotificationOutcome
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import ParentLink
from jupiter.framework.record import (
    Record,
    create_record_action,
    record,
    update_record_action,
)
from jupiter.framework.storage.repository import RecordRepository

_STATUS_AFTER: Final[dict[PushAnswer, NotificationDeliveryStatus]] = {
    PushAnswer.SENT: NotificationDeliveryStatus.SENT,
    PushAnswer.DEVICE_GONE: NotificationDeliveryStatus.DEVICE_GONE,
    PushAnswer.TRY_AGAIN: NotificationDeliveryStatus.TO_TRY_AGAIN,
}


@record("User")
class NotificationLogEntry(Record):
    """What was decided about a nudge, for a user on a day of theirs.

    There is one for each kind and day, whatever was decided, and it is what keeps a
    nudge from being sent twice (ADR 0032).
    """

    user: ParentLink
    kind: NotificationKind
    date: ADate
    outcome: NotificationOutcome
    deliveries: list[NotificationDelivery]

    @staticmethod
    @create_record_action
    def new_nothing_to_say(
        ctx: DomainContext, user_ref_id: EntityId, kind: NotificationKind, date: ADate
    ) -> "NotificationLogEntry":
        """Note that there was nothing to say."""
        return NotificationLogEntry._create(
            ctx,
            user=ParentLink(user_ref_id),
            kind=kind,
            date=date,
            outcome=NotificationOutcome.NOTHING_TO_SAY,
            deliveries=[],
        )

    @staticmethod
    @create_record_action
    def new_nudge(
        ctx: DomainContext,
        user_ref_id: EntityId,
        kind: NotificationKind,
        date: ADate,
        device_ref_ids: list[EntityId],
    ) -> "NotificationLogEntry":
        """Note that some devices are about to be nudged."""
        return NotificationLogEntry._create(
            ctx,
            user=ParentLink(user_ref_id),
            kind=kind,
            date=date,
            outcome=NotificationOutcome.NUDGED,
            deliveries=[
                NotificationDelivery(ref_id, NotificationDeliveryStatus.TRIED)
                for ref_id in device_ref_ids
            ],
        )

    @update_record_action
    def try_again(
        self, ctx: DomainContext, device_ref_ids: list[EntityId]
    ) -> "NotificationLogEntry":
        """Note that some devices are about to be nudged again."""
        return self._with_status(ctx, device_ref_ids, NotificationDeliveryStatus.TRIED)

    @update_record_action
    def note_answer(
        self, ctx: DomainContext, device_ref_id: EntityId, answer: PushAnswer
    ) -> "NotificationLogEntry":
        """Note what came of nudging a device."""
        return self._with_status(ctx, [device_ref_id], _STATUS_AFTER[answer])

    @property
    def to_try_again(self) -> frozenset[EntityId]:
        """The devices that are to be nudged again."""
        return frozenset(
            delivery.device_ref_id
            for delivery in self.deliveries
            if delivery.status == NotificationDeliveryStatus.TO_TRY_AGAIN
        )

    def _with_status(
        self,
        ctx: DomainContext,
        device_ref_ids: Iterable[EntityId],
        status: NotificationDeliveryStatus,
    ) -> "NotificationLogEntry":
        return self._new_version(
            ctx,
            deliveries=[
                (
                    NotificationDelivery(delivery.device_ref_id, status)
                    if delivery.device_ref_id in device_ref_ids
                    else delivery
                )
                for delivery in self.deliveries
            ],
        )

    @property
    def raw_key(self) -> object:
        """The raw key of the entry."""
        return self.key

    @property
    def key(self) -> tuple[EntityId, NotificationKind, ADate]:
        """The key of the entry."""
        return self.user.ref_id, self.kind, self.date


class NotificationLogEntryRepository(
    RecordRepository[NotificationLogEntry, tuple[EntityId, NotificationKind, ADate]],
    abc.ABC,
):
    """A repository of what was decided about nudges."""

    @abc.abstractmethod
    async def remove_all_before(self, user_ref_id: EntityId, date: ADate) -> int:
        """Remove those of a user from before a day, and give how many there were."""
