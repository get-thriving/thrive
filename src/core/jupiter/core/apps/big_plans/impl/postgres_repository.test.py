"""Tests for the Postgres based big plan, stats and milestone repositories."""

from jupiter.core.apps.big_plans.impl.postgres_repository import (
    PostgresBigPlanMilestoneRepository,
    PostgresBigPlanRepository,
    PostgresBigPlanStatsRepository,
)
from jupiter.core.apps.big_plans.testing import repository_checks
from jupiter.core.testing.world import World


async def test_are_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands them out."""
    await repository_checks.repositories_are(
        postgres_world,
        PostgresBigPlanRepository,
        PostgresBigPlanStatsRepository,
        PostgresBigPlanMilestoneRepository,
    )


async def test_completed_big_plans_are_found_by_when_they_ended(
    postgres_world: World,
) -> None:
    """Done or not done, from the first day to the end of the last one."""
    await repository_checks.completed_big_plans_are_found_by_when_they_ended(
        postgres_world
    )


async def test_completed_big_plans_can_leave_some_out(postgres_world: World) -> None:
    """By their ids."""
    await repository_checks.completed_big_plans_can_leave_some_out(postgres_world)


async def test_archived_completed_big_plans_are_found_as_asked(
    postgres_world: World,
) -> None:
    """All of them, those archived for some reasons, or none."""
    await repository_checks.archived_completed_big_plans_are_found_as_asked(
        postgres_world
    )


async def test_stats_count_inbox_tasks_as_they_come_and_go(
    postgres_world: World,
) -> None:
    """Added, done, undone and removed, done or not."""
    await repository_checks.stats_count_inbox_tasks_as_they_come_and_go(postgres_world)


async def test_stats_do_not_count_below_nothing_or_past_all(
    postgres_world: World,
) -> None:
    """Nothing to remove, undo, or do refuses."""
    await repository_checks.stats_do_not_count_below_nothing_or_past_all(postgres_world)


async def test_stats_of_an_unknown_big_plan_are_not_found(
    postgres_world: World,
) -> None:
    """Nothing is counted for it, and nothing can be."""
    await repository_checks.stats_of_an_unknown_big_plan_are_not_found(postgres_world)


async def test_stats_are_made_once_per_big_plan(postgres_world: World) -> None:
    """With the big plan, so a second set is refused."""
    await repository_checks.stats_are_made_once_per_big_plan(postgres_world)


async def test_stats_are_saved_found_and_removed(postgres_world: World) -> None:
    """For one big plan or several."""
    await repository_checks.stats_are_saved_found_and_removed(postgres_world)


async def test_a_big_plan_has_one_milestone_a_day(postgres_world: World) -> None:
    """Even when the first is archived."""
    await repository_checks.a_big_plan_has_one_milestone_a_day(postgres_world)
