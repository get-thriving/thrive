"""Tests for generating the journals the settings ask for."""

from jupiter.core.apps.journals.generation_approach import JournalGenerationApproach
from jupiter.core.apps.journals.source import JournalSource
from jupiter.core.apps.journals.testing.builders import (
    a_journal,
    change_settings,
    generated_journals,
    journals_of,
    writing_tasks_of,
)
from jupiter.core.apps.journals.use_case.regen import (
    JournalRegenArgs,
    JournalRegenUseCase,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.testing.world import World
from jupiter.core.user_workspace_link.user_workspace_link import (
    UserWorkspaceLinkRepository,
)
from jupiter.core.users.testing.timezones import spend_the_evening_in_new_york
from jupiter.framework.base.adate import ADate


async def test_the_journal_of_the_week_is_made_with_its_writing_task(
    world: World,
) -> None:
    """Named for the day three days on, its task due at the end of the week."""
    [journal] = await generated_journals(world)

    assert journal.source == JournalSource.GENERATED
    assert str(journal.name) == "Weekly journal for 2026-06-18"
    assert journal.timeline == "2026,Q2,Jun,W25"
    [task] = await writing_tasks_of(world, journal)
    assert str(task.name) == "Write weekly journal for 2026:W25"
    assert task.due_date == ADate.from_str("2026-06-21")


async def test_making_them_again_makes_nothing_new(world: World) -> None:
    """One journal and one task per period."""
    await generated_journals(world)
    [journal] = await generated_journals(world)

    assert len(await writing_tasks_of(world, journal)) == 1


async def test_a_week_with_a_journal_written_by_hand_is_left_alone(
    world: World,
) -> None:
    """No second journal and no writing task."""
    written = await a_journal(world, "2026-06-18")

    journals = await generated_journals(world)

    assert [it.ref_id for it in journals] == [written.ref_id]
    assert await writing_tasks_of(world, written) == []


async def test_only_journals_are_made_when_the_settings_say_so(world: World) -> None:
    """Without a writing task."""
    await change_settings(
        world,
        generation_approach=JournalGenerationApproach.ONLY_JOURNAL,
        writing_task_eisen=None,
        writing_task_difficulty=None,
    )

    [journal] = await generated_journals(world)

    assert await writing_tasks_of(world, journal) == []


async def test_each_user_gets_journals_in_their_own_workspace(world: World) -> None:
    """Bob's regeneration makes his weekly journal, and nothing for Ada."""
    bob = await another_user(world)
    ada_before = await generated_journals(world)

    await world.execute(JournalRegenUseCase, JournalRegenArgs(), as_user=bob)

    async with world.uow() as uow:
        bob_workspace = await uow.get(UserWorkspaceLinkRepository).load_by_user(bob)
    assert await journals_of(world) == ada_before
    [bobs] = await journals_of(world, bob_workspace.workspace_ref_id)
    assert str(bobs.name) == "Weekly journal for 2026-06-18"


async def test_the_journals_go_by_the_day_of_the_user(world: World) -> None:
    """Three days on from the 30th of June, not from the 1st of July of UTC."""
    await spend_the_evening_in_new_york(world)

    [journal] = await generated_journals(world)

    assert str(journal.name) == "Weekly journal for 2026-07-03"
