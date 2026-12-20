"""Tests for archiving a journal."""

import pytest
from jupiter.core.apps.journals.testing.builders import (
    a_journal,
    generated_journals,
    journal_link,
    load_journal,
)
from jupiter.core.apps.journals.use_case.archive import (
    JournalArchiveArgs,
    JournalArchiveUseCase,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_journal_is_archived_with_all_it_owns(world: World) -> None:
    """Its writing task, note, tags and publishing, each once."""
    [journal] = await generated_journals(world)
    await dress_up(
        world,
        journal_link(journal),
        contact=False,
        location=False,
        note=False,
        publish=True,
    )

    await world.execute(
        JournalArchiveUseCase, JournalArchiveArgs(ref_id=journal.ref_id)
    )

    assert (await load_journal(world, journal)).archived
    assert await what_hangs_off(world, journal_link(journal)) == {
        "inbox_tasks": [True],
        "notes": [True],
        "tag_links": [True],
        "contact_links": [],
        "location_links": [],
        "publish_entities": [True],
    }


async def test_a_writer_can_archive_a_shared_journal(world: World) -> None:
    """A reader cannot."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    journal = await a_journal(world)
    await invite(world, journal_link(journal), bob, level=AccessLevel.WRITER)
    await invite(world, journal_link(journal), carol, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            JournalArchiveUseCase,
            JournalArchiveArgs(ref_id=journal.ref_id),
            as_user=carol,
        )
    await world.execute(
        JournalArchiveUseCase, JournalArchiveArgs(ref_id=journal.ref_id), as_user=bob
    )

    assert (await load_journal(world, journal)).archived


async def test_journals_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    journal = await a_journal(world)
    await world.set_workspace_feature(WorkspaceFeature.JOURNALS, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(
            JournalArchiveUseCase, JournalArchiveArgs(ref_id=journal.ref_id)
        )
