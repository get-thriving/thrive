"""Tests for removing what was decided a while ago."""

from jupiter.core.notifications.notification_kind import NotificationKind
from jupiter.core.notifications.notification_log_entry import (
    NotificationLogEntry,
    NotificationLogEntryRepository,
)
from jupiter.core.notifications.service.remove_old_log_entries import (
    DAYS_TO_KEEP,
    RemoveOldNotificationLogEntriesService,
)
from jupiter.core.notifications.testing.builders import log_of
from jupiter.core.testing.world import World


async def test_what_is_older_than_is_kept_goes(world: World) -> None:
    """The oldest day that is kept stays."""
    today = world.time.get_current_date()
    kept, gone = today.subtract_days(DAYS_TO_KEEP), today.subtract_days(
        DAYS_TO_KEEP + 1
    )
    async with world.uow() as uow:
        for date in (kept, gone):
            await uow.get(NotificationLogEntryRepository).create(
                NotificationLogEntry.new_nothing_to_say(
                    world.domain_context(),
                    world.user_ref_id,
                    NotificationKind.STREAK_LAST_CALL,
                    date,
                )
            )
        user = await world.user()
        assert (
            await RemoveOldNotificationLogEntriesService().do_it(
                world.domain_context(), uow, user
            )
            == 1
        )

    assert [entry.date for entry in await log_of(world)] == [kept]
