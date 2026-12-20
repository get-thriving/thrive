"""Tests for the Sqlite based time plan repositories."""

from jupiter.core.apps.time_plans.impl.sqlite_repository import (
    SqliteTimePlanActivityRepository,
    SqliteTimePlanAspectLinkRepository,
    SqliteTimePlanChapterLinkRepository,
    SqliteTimePlanGoalLinkRepository,
    SqliteTimePlanRepository,
)
from jupiter.core.apps.time_plans.testing import repository_checks
from jupiter.core.testing.world import World


async def test_are_what_sqlite_storage_uses(sqlite_world: World) -> None:
    """The Sqlite storage hands them out."""
    await repository_checks.repositories_are(
        sqlite_world,
        SqliteTimePlanRepository,
        SqliteTimePlanActivityRepository,
        SqliteTimePlanChapterLinkRepository,
        SqliteTimePlanAspectLinkRepository,
        SqliteTimePlanGoalLinkRepository,
    )


async def test_the_plans_of_a_range_are_found_by_period(sqlite_world: World) -> None:
    """Those of the periods asked for, made for a day in the range."""
    await repository_checks.the_plans_of_a_range_are_found_by_period(sqlite_world)


async def test_the_nearest_higher_plan_is_found(sqlite_world: World) -> None:
    """Of the smallest period above that holds the day."""
    await repository_checks.the_nearest_higher_plan_is_found(sqlite_world)


async def test_the_previous_plan_is_the_latest_before(sqlite_world: World) -> None:
    """Of the same period, archived ones only when asked for."""
    await repository_checks.the_previous_plan_is_the_latest_before(sqlite_world)


async def test_there_is_one_live_plan_per_period_and_time(sqlite_world: World) -> None:
    """Another for the same week is refused, until the first is archived."""
    await repository_checks.there_is_one_live_plan_per_period_and_time(sqlite_world)


async def test_the_plans_with_a_target_are_found_through_their_activities(
    sqlite_world: World,
) -> None:
    """One activity per target in a plan."""
    await repository_checks.the_plans_with_a_target_are_found_through_their_activities(
        sqlite_world
    )


async def test_the_life_plan_links_are_kept_and_let_go(sqlite_world: World) -> None:
    """Of a time plan or of a chapter, aspect or goal, once each."""
    await repository_checks.the_life_plan_links_are_kept_and_let_go(sqlite_world)


async def test_a_missing_life_plan_link_is_not_found(sqlite_world: World) -> None:
    """Neither saved nor removed."""
    await repository_checks.a_missing_life_plan_link_is_not_found(sqlite_world)
