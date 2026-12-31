"""Tests for the command that shows the persons."""

from pathlib import Path

from jupiter.cli.command.person_show import PersonShow
from jupiter.cli.testing.commands import run_command
from jupiter.core.apps.prm.sub.person.use_case.archive import (
    PersonArchiveArgs,
    PersonArchiveUseCase,
)
from jupiter.core.apps.prm.testing.builders import a_person, an_occasion
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World


async def test_shows_each_person_by_their_contact_and_catch_up(
    world: World, tmp_path: Path
) -> None:
    """A person is named by their contact, and says how often to catch up."""
    await world.set_workspace_feature(WorkspaceFeature.PRM, True)
    await a_person(world, "Grace Hopper", catch_up_period=RecurringTaskPeriod.MONTHLY)
    await a_person(world, "Alan Turing")

    shown = await run_command(world, tmp_path, PersonShow)

    assert "#1 Grace Hopper Monthly" in shown
    assert "#2 Alan Turing\n" in shown


async def test_shows_the_occasions_of_each_person_when_asked(
    world: World, tmp_path: Path
) -> None:
    """With --include-occasions the occasions come under their person."""
    await world.set_workspace_feature(WorkspaceFeature.PRM, True)
    grace = await a_person(world, "Grace Hopper")
    await an_occasion(world, grace, "Birthday")

    without = await run_command(world, tmp_path, PersonShow)
    with_occasions = await run_command(
        world, tmp_path, PersonShow, "--include-occasions"
    )

    assert "Birthday" not in without
    assert "#1 Birthday Birthday" in with_occasions


async def test_shows_an_archived_person_when_asked(
    world: World, tmp_path: Path
) -> None:
    """With --allow-archived an archived person is listed too."""
    await world.set_workspace_feature(WorkspaceFeature.PRM, True)
    person = await a_person(world, "Grace Hopper")
    await world.execute(PersonArchiveUseCase, PersonArchiveArgs(ref_id=person.ref_id))

    assert "Grace Hopper" not in await run_command(world, tmp_path, PersonShow)
    assert "Grace Hopper" in await run_command(
        world, tmp_path, PersonShow, "--allow-archived"
    )
