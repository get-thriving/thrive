"""Tests for finding what day it is in a workspace."""

import pytest
from jupiter.core.common.sub.access.testing.builders import another_user, workspace_of
from jupiter.core.common.timezone import Timezone
from jupiter.core.testing.world import World
from jupiter.core.user_workspace_link.service.load_workspace_today import (
    LoadWorkspaceTodayService,
)
from jupiter.core.users.testing.timezones import (
    NEW_YORK,
    NEW_YORK_EVENING,
    SYDNEY,
    SYDNEY_MORNING,
    move_to,
)
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.timestamp import Timestamp


@pytest.mark.parametrize(
    ("timezone", "right_now", "today"),
    [
        (NEW_YORK, NEW_YORK_EVENING, "2026-06-30"),
        (SYDNEY, SYDNEY_MORNING, "2026-07-01"),
    ],
)
async def test_it_is_the_day_of_its_user(
    world: World, timezone: Timezone, right_now: Timestamp, today: str
) -> None:
    """In their time zone, not in UTC."""
    await move_to(world, timezone)

    async with world.uow() as uow:
        found = await LoadWorkspaceTodayService().do_it(
            uow, world.workspace_ref_id, right_now
        )

    assert found == ADate.from_str(today)


async def test_each_workspace_has_its_own_day(world: World) -> None:
    """Bob's goes by Bob, wherever the others live."""
    bob = await another_user(world)
    await move_to(world, NEW_YORK)

    async with world.uow() as uow:
        found = await LoadWorkspaceTodayService().do_it(
            uow, await workspace_of(world, bob), NEW_YORK_EVENING
        )

    assert found == ADate.from_str("2026-07-01")
