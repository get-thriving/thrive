"""What the repositories of nudges do, on each backend. See ADR 0027."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.notifications.device_notification_settings import (
    DeviceNotificationSettings,
    DeviceNotificationSettingsRepository,
)
from jupiter.core.notifications.notification_kind import NotificationKind
from jupiter.core.notifications.notification_log_entry import (
    NotificationLogEntry,
    NotificationLogEntryRepository,
)
from jupiter.core.notifications.notification_settings import (
    NotificationSettings,
    NotificationSettingsRepository,
)
from jupiter.core.notifications.push_answer import PushAnswer
from jupiter.core.notifications.testing.builders import an_address
from jupiter.core.testing.world import World
from jupiter.core.users.sub.device.testing.builders import (
    ANOTHER_BROWSER,
    a_browser_registering,
    register,
)
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import (
    RecordAlreadyExistsError,
    RecordNotFoundError,
)

_HABITS = NotificationKind.HABITS_OF_THE_DAY
_STREAK = NotificationKind.STREAK_LAST_CALL
_NOBODY = EntityId("999999")


async def repositories_are(
    world: World, settings: type, devices: type, log: type
) -> None:
    """The storage hands out the repositories of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get(NotificationSettingsRepository), settings)
        assert isinstance(uow.get_for(NotificationSettings), settings)
        assert isinstance(uow.get(DeviceNotificationSettingsRepository), devices)
        assert isinstance(uow.get(NotificationLogEntryRepository), log)


async def settings_are_found_for_users(world: World) -> None:
    """Of the users asked for, and nobody else's."""
    grace, _ = await world.sign_up(EmailAddress("grace@example.com"))
    await world.sign_up(EmailAddress("bob@example.com"))

    async with world.uow() as uow:
        repository = uow.get(NotificationSettingsRepository)
        found = await repository.find_all_for_users([world.user_ref_id, grace])
        assert {s.user.ref_id for s in found} == {world.user_ref_id, grace}
        assert await repository.find_all_for_users([]) == []


async def device_settings_are_kept_by_device(world: World) -> None:
    """Made once, saved, removed."""
    device = await register(world)
    ctx = world.domain_context()
    settings = DeviceNotificationSettings.new_device_notification_settings(
        ctx, device.ref_id, world.user_ref_id, an_address()
    )

    async with world.uow() as uow:
        repository = uow.get(DeviceNotificationSettingsRepository)
        assert await repository.load_by_key_optional(device.ref_id) is None
        with pytest.raises(RecordNotFoundError):
            await repository.save(settings)
        with pytest.raises(RecordNotFoundError):
            await repository.remove(device.ref_id)
        await repository.create(settings)

    async with world.uow() as uow:
        repository = uow.get(DeviceNotificationSettingsRepository)
        assert await repository.load_by_key_optional(device.ref_id) == settings
        changed = settings.switch(ctx, is_on=False).disconnect(ctx)
        await repository.save(changed)
        assert await repository.find_all(device.ref_id) == [changed]
        assert await repository.find_all([device.ref_id, _NOBODY]) == [changed]
        await repository.remove(device.ref_id)
        assert await repository.find_all(device.ref_id) == []


async def a_device_has_one_set_of_settings(world: World) -> None:
    """A second one is refused."""
    device = await register(world)
    settings = DeviceNotificationSettings.new_device_notification_settings(
        world.domain_context(), device.ref_id, world.user_ref_id, an_address()
    )
    async with world.uow() as uow:
        await uow.get(DeviceNotificationSettingsRepository).create(settings)
    with pytest.raises(RecordAlreadyExistsError):
        async with world.uow() as uow:
            await uow.get(DeviceNotificationSettingsRepository).create(settings)


async def device_settings_are_found(world: World) -> None:
    """By user, by address, and all there is to send to."""
    grace, _ = await world.sign_up(EmailAddress("grace@example.com"))
    ctx = world.domain_context()
    mine = await register(world)
    my_other = await register(world, a_browser_registering(ANOTHER_BROWSER))
    graces = await register(world, as_user=grace)

    async with world.uow() as uow:
        repository = uow.get(DeviceNotificationSettingsRepository)
        new = DeviceNotificationSettings.new_device_notification_settings
        one = await repository.create(
            new(ctx, mine.ref_id, world.user_ref_id, an_address("one"))
        )
        off = await repository.create(
            new(ctx, my_other.ref_id, world.user_ref_id, an_address("two")).disconnect(
                ctx
            )
        )
        hers = await repository.create(
            new(ctx, graces.ref_id, grace, an_address("one"))
        )

        assert await repository.find_all_for_user(world.user_ref_id) == [one, off]
        assert await repository.find_all_for_user(grace) == [hers]
        assert await repository.find_all_to_send_to() == [one, hers]
        assert await repository.find_all_at(an_address("one")) == [one, hers]
        assert await repository.find_all_at(an_address("two")) == []

        await repository.save(one.switch(ctx, is_on=False))
        assert await repository.find_all_to_send_to() == [hers]


async def log_entries_are_kept_by_user_kind_and_day(world: World) -> None:
    """Made once, saved, removed."""
    ctx = world.domain_context()
    today = ADate.from_str("2026-06-15")
    device = EntityId("7")
    entry = NotificationLogEntry.new_nudge(
        ctx, world.user_ref_id, _HABITS, today, [device]
    )

    async with world.uow() as uow:
        repository = uow.get(NotificationLogEntryRepository)
        assert await repository.load_by_key_optional(entry.key) is None
        with pytest.raises(RecordNotFoundError):
            await repository.save(entry)
        with pytest.raises(RecordNotFoundError):
            await repository.remove(entry.key)
        await repository.create(entry)
        assert (
            await repository.load_by_key_optional((world.user_ref_id, _STREAK, today))
            is None
        )

    async with world.uow() as uow:
        repository = uow.get(NotificationLogEntryRepository)
        assert await repository.load_by_key_optional(entry.key) == entry
        answered = entry.note_answer(ctx, device, PushAnswer.SENT)
        await repository.save(answered)
        assert await repository.find_all([world.user_ref_id, _NOBODY]) == [answered]
        await repository.remove(entry.key)
        assert await repository.find_all(world.user_ref_id) == []


async def a_kind_and_day_have_one_log_entry(world: World) -> None:
    """A second one is refused, so two crons at once can't both nudge."""
    entry = NotificationLogEntry.new_nothing_to_say(
        world.domain_context(), world.user_ref_id, _HABITS, ADate.from_str("2026-06-15")
    )
    async with world.uow() as uow:
        await uow.get(NotificationLogEntryRepository).create(entry)
    with pytest.raises(RecordAlreadyExistsError):
        async with world.uow() as uow:
            await uow.get(NotificationLogEntryRepository).create(entry)


async def old_log_entries_are_removed(world: World) -> None:
    """Of one user, from before a day."""
    grace, _ = await world.sign_up(EmailAddress("grace@example.com"))
    ctx = world.domain_context()
    new = NotificationLogEntry.new_nothing_to_say
    days = [ADate.from_str(f"2026-06-{day}") for day in (13, 14, 15)]

    async with world.uow() as uow:
        repository = uow.get(NotificationLogEntryRepository)
        for day in days:
            await repository.create(new(ctx, world.user_ref_id, _HABITS, day))
        await repository.create(new(ctx, grace, _HABITS, days[0]))

        assert await repository.remove_all_before(world.user_ref_id, days[2]) == 2
        assert [e.date for e in await repository.find_all(world.user_ref_id)] == [
            days[2]
        ]
        assert len(await repository.find_all(grace)) == 1
