"""Tests for the command that updates a big plan.

When the update finishes the big plan, the CLI says what it scored after the
command is done.
"""

from pathlib import Path

import pytest
from jupiter.cli.command.big_plan_update import BigPlanUpdate
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.status import BigPlanStatus
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.features import UserFeature
from jupiter.core.testing.world import World
from jupiter.core.users.use_case.change_feature_flags import (
    UserChangeFeatureFlagsArgs,
    UserChangeFeatureFlagsUseCase,
)

_RANDINT = "jupiter.core.gamification.score_log_entry.random.randint"


@pytest.fixture(name="gamification", autouse=True)
async def _gamification(world: World) -> None:
    """The scores are for the users who turned them on; the tests' user does."""
    await world.execute(
        UserChangeFeatureFlagsUseCase,
        UserChangeFeatureFlagsArgs(feature_flags={UserFeature.GAMIFICATION}),
    )


async def _without_gamification(world: World) -> None:
    await world.execute(
        UserChangeFeatureFlagsUseCase, UserChangeFeatureFlagsArgs(feature_flags=set())
    )


async def _status_of(world: World, big_plan: BigPlan) -> BigPlanStatus:
    async with world.uow() as uow:
        return (await uow.get_for(BigPlan).load_by_id(big_plan.ref_id)).status


async def test_congratulates_on_a_big_plan_done(world: World, tmp_path: Path) -> None:
    """Finishing a big plan scores points, and says the totals for the day and week."""
    big_plan = await a_big_plan(world, "Move house")

    shown = await run_command(
        world,
        tmp_path,
        BigPlanUpdate,
        "--ref-id",
        str(big_plan.ref_id),
        "--status",
        "done",
    )

    assert await _status_of(world, big_plan) == BigPlanStatus.DONE
    assert shown == (
        "Congratulations! You scored 10 points. "
        "Which brings your total for today to 10 and for this week to 10."
    )


async def test_commiserates_on_a_big_plan_not_done(
    world: World, tmp_path: Path
) -> None:
    """Giving up on a big plan loses points."""
    big_plan = await a_big_plan(world, "Move house")

    shown = await run_command(
        world,
        tmp_path,
        BigPlanUpdate,
        "--ref-id",
        str(big_plan.ref_id),
        "--status",
        "not-done",
    )

    assert shown.startswith("Ah snap! You scored -10 points. ")


async def test_never_gives_a_big_plan_the_lucky_puppy_bonus(
    world: World, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """The bonus is for inbox tasks: a big plan scores the same, lucky or not."""
    monkeypatch.setattr(_RANDINT, lambda a, b: 0)
    big_plan = await a_big_plan(world, "Move house")

    shown = await run_command(
        world,
        tmp_path,
        BigPlanUpdate,
        "--ref-id",
        str(big_plan.ref_id),
        "--status",
        "done",
    )

    assert shown.startswith("Congratulations! You scored 10 points. Which")


async def test_says_nothing_for_an_update_that_scores_nothing(
    world: World, tmp_path: Path
) -> None:
    """A new name is saved, with nothing to say about it."""
    big_plan = await a_big_plan(world, "Move house")

    shown = await run_command(
        world,
        tmp_path,
        BigPlanUpdate,
        "--ref-id",
        str(big_plan.ref_id),
        "--name",
        "Move flat",
    )

    assert shown.strip() == ""
    async with world.uow() as uow:
        saved = await uow.get_for(BigPlan).load_by_id(big_plan.ref_id)
    assert str(saved.name) == "Move flat"


async def test_says_nothing_without_gamification(world: World, tmp_path: Path) -> None:
    """A user who keeps no score is told none."""
    await _without_gamification(world)
    big_plan = await a_big_plan(world, "Move house")

    shown = await run_command(
        world,
        tmp_path,
        BigPlanUpdate,
        "--ref-id",
        str(big_plan.ref_id),
        "--status",
        "done",
    )

    assert shown.strip() == ""
    assert await _status_of(world, big_plan) == BigPlanStatus.DONE
