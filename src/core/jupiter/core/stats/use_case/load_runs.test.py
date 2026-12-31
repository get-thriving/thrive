"""Tests for loading the past runs of stats."""

from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.stats.use_case.do import StatsDoArgs, StatsDoUseCase
from jupiter.core.stats.use_case.load_runs import (
    StatsLoadRunsArgs,
    StatsLoadRunsUseCase,
)
from jupiter.core.sync_target import SyncTarget
from jupiter.core.testing.world import World


def _args(targets: list[SyncTarget] | None) -> StatsDoArgs:
    return StatsDoArgs(
        today=None,
        stats_targets=targets,
        filter_habit_ref_ids=None,
        filter_big_plan_ref_ids=None,
        filter_journal_ref_ids=None,
    )


async def test_the_runs_of_the_workspace_come_newest_first(world: World) -> None:
    """Not those of another workspace."""
    bob = await another_user(world, "Bob")
    await world.execute(StatsDoUseCase, _args([SyncTarget.HABITS]))
    await world.execute(StatsDoUseCase, _args([SyncTarget.BIG_PLANS]))
    await world.execute(StatsDoUseCase, _args(None), as_user=bob)

    result = await world.execute(StatsLoadRunsUseCase, StatsLoadRunsArgs())

    assert [e.stats_targets for e in result.entries] == [
        [SyncTarget.BIG_PLANS],
        [SyncTarget.HABITS],
    ]
