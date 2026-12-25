"""Tests for loading the past runs of task generation."""

from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.gen.use_case.do import GenDoArgs, GenDoUseCase
from jupiter.core.gen.use_case.load_runs import GenLoadRunsArgs, GenLoadRunsUseCase
from jupiter.core.sync_target import SyncTarget
from jupiter.core.testing.world import World


def _args(targets: list[SyncTarget] | None) -> GenDoArgs:
    return GenDoArgs(
        gen_even_if_not_modified=False,
        today=None,
        gen_targets=targets,
        period=None,
        filter_aspect_ref_ids=None,
        filter_habit_ref_ids=None,
        filter_chore_ref_ids=None,
        filter_metric_ref_ids=None,
        filter_person_ref_ids=None,
        filter_slack_task_ref_ids=None,
        filter_email_task_ref_ids=None,
    )


async def test_the_runs_of_the_workspace_come_newest_first(world: World) -> None:
    """Not those of another workspace."""
    bob = await another_user(world, "Bob")
    before = await world.execute(GenLoadRunsUseCase, GenLoadRunsArgs())
    await world.execute(GenDoUseCase, _args([SyncTarget.HABITS]))
    await world.execute(GenDoUseCase, _args([SyncTarget.CHORES]))
    await world.execute(GenDoUseCase, _args(None), as_user=bob)

    result = await world.execute(GenLoadRunsUseCase, GenLoadRunsArgs())

    new = result.entries[: len(result.entries) - len(before.entries)]
    assert [e.gen_targets for e in new] == [[SyncTarget.CHORES], [SyncTarget.HABITS]]
    assert all(not e.opened for e in result.entries)
