"""Tests for syncing the external calendars of a workspace."""

import pytest
from jupiter.core.apps.schedule.testing.builders import (
    an_external_stream,
    an_ical,
    an_ical_full_days_event,
    an_ical_in_day_event,
    events_full_days_of,
    events_in_day_of,
    serve_ical,
    sync,
    sync_log_entries_of,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.use_case import UnavailableForContextError


async def test_the_workspaces_calendars_are_synced_as_of_today(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Today is the clock's, unless one is given, and the sync is logged."""
    stream = await an_external_stream(world, monkeypatch)
    serve_ical(
        monkeypatch,
        an_ical(
            "Team",
            an_ical_in_day_event("a@x", "Stand-up"),
            an_ical_full_days_event("b@x", "Old", "20240301", "20240302"),
        ),
    )

    await sync(world)
    await sync(world, today="2025-06-15", even_if_not_modified=True)

    first, second = await sync_log_entries_of(world)
    assert str(first.today) == "2026-06-15"
    assert not first.sync_even_if_not_modified
    assert str(second.today) == "2025-06-15"
    assert second.sync_even_if_not_modified
    assert not first.opened
    assert not second.opened
    assert [str(e.name) for e in await events_in_day_of(world, stream)] == ["Stand-up"]
    assert [str(e.name) for e in await events_full_days_of(world, stream)] == ["Old"]


async def test_only_the_streams_asked_for_are_synced(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The others wait for the next sync."""
    first = await an_external_stream(world, monkeypatch)
    second = await an_external_stream(world, monkeypatch)
    serve_ical(monkeypatch, an_ical("Team", an_ical_in_day_event("a@x", "Stand-up")))

    await sync(world, streams=[second])

    assert await events_in_day_of(world, first) == []
    assert len(await events_in_day_of(world, second)) == 1


async def test_someone_syncs_their_own_workspace_only(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Another's calendars are theirs to sync."""
    bob = await another_user(world)
    stream = await an_external_stream(world, monkeypatch)
    served = serve_ical(
        monkeypatch, an_ical("Team", an_ical_in_day_event("a@x", "Stand-up"))
    )

    await sync(world, as_user=bob)

    assert served.asked_for == []
    assert await events_in_day_of(world, stream) == []
    assert len(await sync_log_entries_of(world)) == 0


async def test_there_is_no_sync_without_the_schedule(world: World) -> None:
    """The feature has to be on."""
    await world.set_workspace_feature(WorkspaceFeature.SCHEDULE, False)

    with pytest.raises(UnavailableForContextError):
        await sync(world)
