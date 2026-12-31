"""Tests for loading the last runs of the external calendar sync."""

import pytest
from jupiter.core.apps.schedule.sub.external_sync_log.use_case.load_runs import (
    ScheduleExternalSyncLoadRunsArgs,
    ScheduleExternalSyncLoadRunsResult,
    ScheduleExternalSyncLoadRunsUseCase,
)
from jupiter.core.apps.schedule.testing.builders import (
    an_external_stream,
    serve_ical,
    sync,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.use_case import UnavailableForContextError


async def _load(
    world: World, *, as_user: EntityId | None = None
) -> ScheduleExternalSyncLoadRunsResult:
    return await world.execute(
        ScheduleExternalSyncLoadRunsUseCase,
        ScheduleExternalSyncLoadRunsArgs(),
        as_user=as_user,
    )


async def test_the_last_runs_are_loaded_newest_first(
    world: World, monkeypatch: pytest.MonkeyPatch
) -> None:
    """With how each stream went."""
    stream = await an_external_stream(world, monkeypatch)
    await sync(world, today="2026-06-14")
    world.time.advance(minutes=1)
    serve_ical(monkeypatch, status_code=500)
    await sync(world, today="2026-06-15")

    result = await _load(world)

    assert [str(entry.today) for entry in result.entries] == [
        "2026-06-15",
        "2026-06-14",
    ]
    assert [r.success for r in result.entries[0].per_stream_results] == [False]
    assert [r.success for r in result.entries[1].per_stream_results] == [True]
    assert result.entries[0].per_stream_results[0].schedule_stream_ref_id == (
        stream.ref_id
    )


async def test_only_the_last_thirty_runs_are_loaded(world: World) -> None:
    """Older ones stay in the log."""
    for day in range(1, 32):
        await sync(world, today=f"2026-05-{day:02d}")
        world.time.advance(minutes=1)

    result = await _load(world)

    assert len(result.entries) == 30
    assert str(result.entries[0].today) == "2026-05-31"
    assert str(result.entries[-1].today) == "2026-05-02"


async def test_someone_sees_the_runs_of_their_own_workspace(world: World) -> None:
    """Not another's."""
    bob = await another_user(world)
    await sync(world)

    assert len((await _load(world)).entries) == 1
    assert (await _load(world, as_user=bob)).entries == []


async def test_there_are_no_runs_without_the_schedule(world: World) -> None:
    """The feature has to be on."""
    await world.set_workspace_feature(WorkspaceFeature.SCHEDULE, False)

    with pytest.raises(UnavailableForContextError):
        await _load(world)
