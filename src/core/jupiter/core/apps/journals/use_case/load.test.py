"""Tests for loading a journal."""

import pytest
from jupiter.core.apps.journals.testing.builders import a_journal, journal_link
from jupiter.core.apps.journals.use_case.archive import (
    JournalArchiveArgs,
    JournalArchiveUseCase,
)
from jupiter.core.apps.journals.use_case.load import (
    JournalLoadArgs,
    JournalLoadUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import UnavailableForContextError


def _args(ref_id: EntityId, allow_archived: bool = False) -> JournalLoadArgs:
    return JournalLoadArgs(ref_id=ref_id, allow_archived=allow_archived)


async def test_a_journal_is_loaded_with_the_ones_under_it(world: World) -> None:
    """And the access of the one asking."""
    monthly = await a_journal(world, period=RecurringTaskPeriod.MONTHLY)
    weekly = await a_journal(world)

    result = await world.execute(JournalLoadUseCase, _args(monthly.ref_id))

    assert result.journal.ref_id == monthly.ref_id
    assert [it.ref_id for it in result.sub_period_journals] == [weekly.ref_id]
    assert result.access_status is not None
    assert result.access_status.user_ref_id == world.user_ref_id


async def test_an_archived_journal_is_loaded_only_when_asked(world: World) -> None:
    """With its archived note."""
    journal = await a_journal(world)
    await world.execute(
        JournalArchiveUseCase, JournalArchiveArgs(ref_id=journal.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await world.execute(JournalLoadUseCase, _args(journal.ref_id))
    result = await world.execute(
        JournalLoadUseCase, _args(journal.ref_id, allow_archived=True)
    )

    assert result.journal.archived
    assert result.note.archived


async def test_a_reader_loads_it_but_a_stranger_cannot(world: World) -> None:
    """The reader sees whose it is."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    journal = await a_journal(world)
    await invite(world, journal_link(journal), bob, level=AccessLevel.READER)

    result = await world.execute(JournalLoadUseCase, _args(journal.ref_id), as_user=bob)

    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.READER
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(JournalLoadUseCase, _args(journal.ref_id), as_user=carol)


async def test_journals_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    journal = await a_journal(world)
    await world.set_workspace_feature(WorkspaceFeature.JOURNALS, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(JournalLoadUseCase, _args(journal.ref_id))
