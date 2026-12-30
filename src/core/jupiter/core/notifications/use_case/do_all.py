"""Nudge every user whose time has come."""

import logging
from collections import defaultdict

from jupiter.core.config import (
    JupiterBackgroundMutationContext,
    JupiterBackgroundMutationUseCase,
)
from jupiter.core.notifications.device_notification_settings import (
    DeviceNotificationSettings,
    DeviceNotificationSettingsRepository,
)
from jupiter.core.notifications.notification_kind import NotificationKind
from jupiter.core.notifications.notification_settings import (
    NotificationSettingsRepository,
)
from jupiter.core.notifications.service.nudge_user import NudgeUserService
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.use_case import background_mutation_use_case
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args

LOGGER = logging.getLogger(__name__)


@use_case_args
class NotificationsDoAllArgs(UseCaseArgsBase):
    """Args for the notifications cron."""


@background_mutation_use_case("*/10 * * * *")
class NotificationsDoAllUseCase(
    JupiterBackgroundMutationUseCase[NotificationsDoAllArgs, None]
):
    """Nudge every user whose time has come, on the devices that want it.

    Whether there is something to say is decided at that moment, and nothing is
    prepared ahead, so doing what a nudge is about is all it takes to not get it. Only
    users with a device to send to are looked at, and of those only the ones whose time
    it is have anything about their day loaded (ADR 0032).

    One user failing must not keep the others from being nudged, so each is tried on
    their own, and the failure is logged.
    """

    async def _execute(
        self, context: JupiterBackgroundMutationContext, args: NotificationsDoAllArgs
    ) -> None:
        """Execute the command's action."""
        ctx = context.domain_context
        nudge_user = NudgeUserService(
            self._ports.domain_storage_engine,
            self._ports.notification_sender,
            self._global_properties.hosting,
        )

        nudged = 0
        failed = 0
        due = await self._find_due(ctx.action_timestamp)
        LOGGER.info("notifications_do_all starting due=%d", len(due))
        for user, kind, devices in due:
            try:
                nudged += await nudge_user.do_it(ctx, user, kind, devices)
            except Exception:
                failed += 1
                LOGGER.exception(
                    "notifications_do_all failed for user ref_id=%s; "
                    "skipping and continuing with the remaining ones",
                    user.ref_id,
                )
        LOGGER.info(
            "notifications_do_all finished due=%d nudged=%d failed=%d",
            len(due),
            nudged,
            failed,
        )

    async def _find_due(
        self, right_now: Timestamp
    ) -> list[tuple[User, NotificationKind, list[DeviceNotificationSettings]]]:
        """The users whose time for a kind of nudge it is, and the devices that want it."""
        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            devices_by_user: dict[EntityId, list[DeviceNotificationSettings]] = (
                defaultdict(list)
            )
            for device in await uow.get(
                DeviceNotificationSettingsRepository
            ).find_all_connected():
                devices_by_user[device.user_ref_id].append(device)
            user_ref_ids = list(devices_by_user)
            users = await uow.get_for(User).find_all(
                allow_archived=False, filter_ref_ids=user_ref_ids
            )
            settings_by_user = {
                settings.user.ref_id: settings
                for settings in await uow.get(
                    NotificationSettingsRepository
                ).find_all_for_users(user_ref_ids)
            }

        due = []
        for user in users:
            settings = settings_by_user[user.ref_id]
            local_time = user.local_time(right_now)
            for kind in NotificationKind:
                devices = [d for d in devices_by_user[user.ref_id] if d.wants(kind)]
                if len(devices) > 0 and settings.is_time_for(kind, local_time):
                    due.append((user, kind, devices))
        return due
