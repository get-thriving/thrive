"""Tests for the message of the day a user sees."""

from jupiter.core.apps.motd.root import MOTDs
from jupiter.core.apps.motd.use_case.get_for_today import (
    MOTDGetForTodayArgs,
    MOTDGetForTodayUseCase,
)
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import World


async def test_the_same_day_gives_the_same_message(world: World) -> None:
    """Asking twice in a day is the same answer, and it is one of the messages."""
    first = await world.execute(MOTDGetForTodayUseCase, MOTDGetForTodayArgs())
    second = await world.execute(MOTDGetForTodayUseCase, MOTDGetForTodayArgs())

    assert first.motd == second.motd
    assert first.motd in MOTDs


async def test_the_message_changes_with_the_day_and_the_user(world: World) -> None:
    """Over a few weeks, and across a few users, the messages vary."""
    grace_ref_id, _ = await world.sign_up(EmailAddress("grace@example.com"))
    by_day = set()
    for _ in range(21):
        by_day.add(
            (await world.execute(MOTDGetForTodayUseCase, MOTDGetForTodayArgs())).motd
        )
        world.time.advance(days=1)
    adas = await world.execute(MOTDGetForTodayUseCase, MOTDGetForTodayArgs())
    graces = [
        (
            await world.execute(
                MOTDGetForTodayUseCase, MOTDGetForTodayArgs(), as_user=grace_ref_id
            )
        ).motd
    ]
    for _ in range(10):
        world.time.advance(days=1)
        graces.append(
            (
                await world.execute(
                    MOTDGetForTodayUseCase,
                    MOTDGetForTodayArgs(),
                    as_user=grace_ref_id,
                )
            ).motd
        )

    assert len(by_day) > 5
    assert adas.motd in MOTDs
    assert len(set(graces)) > 3
