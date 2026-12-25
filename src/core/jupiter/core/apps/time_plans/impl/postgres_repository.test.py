"""Tests for the Postgres based time plan repositories."""

from jupiter.core.apps.time_plans.impl.postgres_repository import (
    PostgresTimePlanActivityRepository,
    PostgresTimePlanAspectLinkRepository,
    PostgresTimePlanChapterLinkRepository,
    PostgresTimePlanGoalLinkRepository,
    PostgresTimePlanRepository,
)
from jupiter.core.apps.time_plans.testing import repository_checks
from jupiter.core.testing.world import World


async def test_are_what_postgres_storage_uses(postgres_world: World) -> None:
    """The Postgres storage hands them out."""
    await repository_checks.repositories_are(
        postgres_world,
        PostgresTimePlanRepository,
        PostgresTimePlanActivityRepository,
        PostgresTimePlanChapterLinkRepository,
        PostgresTimePlanAspectLinkRepository,
        PostgresTimePlanGoalLinkRepository,
    )


async def test_the_plans_of_a_range_are_found_by_period(postgres_world: World) -> None:
    """Those of the periods asked for, made for a day in the range."""
    await repository_checks.the_plans_of_a_range_are_found_by_period(postgres_world)


async def test_the_nearest_higher_plan_is_found(postgres_world: World) -> None:
    """Of the smallest period above that holds the day."""
    await repository_checks.the_nearest_higher_plan_is_found(postgres_world)


async def test_the_previous_plan_is_the_latest_before(postgres_world: World) -> None:
    """Of the same period, archived ones only when asked for."""
    await repository_checks.the_previous_plan_is_the_latest_before(postgres_world)


async def test_there_is_one_live_plan_per_period_and_time(
    postgres_world: World,
) -> None:
    """Another for the same week is refused, until the first is archived."""
    await repository_checks.there_is_one_live_plan_per_period_and_time(postgres_world)


async def test_the_plans_with_a_target_are_found_through_their_activities(
    postgres_world: World,
) -> None:
    """One activity per target in a plan."""
    await repository_checks.the_plans_with_a_target_are_found_through_their_activities(
        postgres_world
    )


async def test_the_life_plan_links_are_kept_and_let_go(postgres_world: World) -> None:
    """Of a time plan or of a chapter, aspect or goal, once each."""
    await repository_checks.the_life_plan_links_are_kept_and_let_go(postgres_world)


async def test_a_missing_life_plan_link_is_not_found(postgres_world: World) -> None:
    """Neither saved nor removed."""
    await repository_checks.a_missing_life_plan_link_is_not_found(postgres_world)
