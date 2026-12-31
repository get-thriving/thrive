"""Tests for loading the past runs of garbage collection."""

from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.gc.use_case.do import GCDoArgs, GCDoUseCase
from jupiter.core.gc.use_case.load_runs import GCLoadRunsArgs, GCLoadRunsUseCase
from jupiter.core.sync_target import SyncTarget
from jupiter.core.testing.world import World


async def test_the_runs_of_the_workspace_come_newest_first(world: World) -> None:
    """Not those of another workspace."""
    bob = await another_user(world, "Bob")
    await world.execute(GCDoUseCase, GCDoArgs(gc_targets=[SyncTarget.TODO_TASKS]))
    world.time.advance(minutes=1)
    await world.execute(GCDoUseCase, GCDoArgs(gc_targets=[SyncTarget.BIG_PLANS]))
    await world.execute(GCDoUseCase, GCDoArgs(gc_targets=None), as_user=bob)

    result = await world.execute(GCLoadRunsUseCase, GCLoadRunsArgs())

    assert [e.gc_targets for e in result.entries] == [
        [SyncTarget.BIG_PLANS],
        [SyncTarget.TODO_TASKS],
    ]
    assert all(not e.opened for e in result.entries)
