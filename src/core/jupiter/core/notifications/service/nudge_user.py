"""Nudge a user, once."""

import logging
from typing import Final

from jupiter.core.hosting import Hosting
from jupiter.core.notifications.device_notification_settings import (
    DeviceNotificationSettings,
)
from jupiter.core.notifications.notification import Notification
from jupiter.core.notifications.notification_kind import NotificationKind
from jupiter.core.notifications.notification_log_entry import (
    NotificationLogEntry,
    NotificationLogEntryRepository,
)
from jupiter.core.notifications.notification_sender import NotificationSender
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.core.notifications.service.decide_nudge import DecideNudgeService
from jupiter.core.notifications.service.send_to_device import SendToDeviceService
from jupiter.core.users.root import User
from jupiter.framework.context import DomainContext
from jupiter.framework.storage.repository import DomainStorageEngine

LOGGER = logging.getLogger(__name__)


class NudgeUserService:
    """Nudge a user about something on their devices, once a day.

    What is decided is written down first, with the devices we are about to try, and
    only then sent. So if this dies halfway a nudge may be lost, but none is sent twice.
    After that, only the devices whose push service said to try again are sent to, and
    only if there is still something to say (ADR 0032).
    """

    _storage_engine: Final[DomainStorageEngine]
    _decide: Final[DecideNudgeService]
    _send: Final[SendToDeviceService]

    def __init__(
        self,
        storage_engine: DomainStorageEngine,
        sender: NotificationSender,
        hosting: Hosting,
    ) -> None:
        """Constructor."""
        self._storage_engine = storage_engine
        self._decide = DecideNudgeService(hosting)
        self._send = SendToDeviceService(storage_engine, sender)

    async def do_it(
        self,
        ctx: DomainContext,
        user: User,
        kind: NotificationKind,
        devices: list[DeviceNotificationSettings],
    ) -> int:
        """Nudge the user on these devices of theirs, and give how many got it."""
        notification, devices = await self._decide_and_note(ctx, user, kind, devices)
        if notification is None:
            return 0

        sent = 0
        for device in devices:
            assert device.push_address is not None, "The cron finds only ones with one"
            try:
                answer = await self._send.do_it(
                    ctx, device.key, device.push_address, notification
                )
            except Exception:
                # We can't tell whether it was sent, so it stays as tried.
                LOGGER.exception(
                    "Could not nudge device ref_id=%s about %s", device.key, kind
                )
                continue
            await self._note_answer(ctx, user, kind, device, answer)
            if answer == PushAnswer.SENT:
                sent += 1
        return sent

    async def _decide_and_note(
        self,
        ctx: DomainContext,
        user: User,
        kind: NotificationKind,
        devices: list[DeviceNotificationSettings],
    ) -> tuple[Notification | None, list[DeviceNotificationSettings]]:
        """What to send and to which devices, once that is written down."""
        right_now = ctx.action_timestamp
        today = user.local_date(right_now)
        async with self._storage_engine.get_unit_of_work() as uow:
            repository = uow.get(NotificationLogEntryRepository)
            entry = await repository.load_by_key_optional((user.ref_id, kind, today))
            if entry is not None:
                devices = [d for d in devices if d.key in entry.to_try_again]
                if len(devices) == 0:
                    LOGGER.info(
                        "Not nudging user ref_id=%s about %s: already decided today",
                        user.ref_id,
                        kind,
                    )
                    return None, []

            notification = await self._decide.do_it(uow, user, kind, right_now)
            if notification is None:
                LOGGER.info(
                    "Not nudging user ref_id=%s about %s: nothing to say",
                    user.ref_id,
                    kind,
                )
            device_ref_ids = [d.key for d in devices]
            if entry is None and notification is None:
                await repository.create(
                    NotificationLogEntry.new_nothing_to_say(
                        ctx, user.ref_id, kind, today
                    )
                )
            elif entry is None:
                await repository.create(
                    NotificationLogEntry.new_nudge(
                        ctx, user.ref_id, kind, today, device_ref_ids
                    )
                )
            elif notification is not None:
                await repository.save(entry.try_again(ctx, device_ref_ids))
            return notification, devices

    async def _note_answer(
        self,
        ctx: DomainContext,
        user: User,
        kind: NotificationKind,
        device: DeviceNotificationSettings,
        answer: PushAnswer,
    ) -> None:
        today = user.local_date(ctx.action_timestamp)
        async with self._storage_engine.get_unit_of_work() as uow:
            repository = uow.get(NotificationLogEntryRepository)
            entry = await repository.load_by_key_optional((user.ref_id, kind, today))
            # It goes with the account, if that was closed in the meantime.
            if entry is not None:
                await repository.save(entry.note_answer(ctx, device.key, answer))
