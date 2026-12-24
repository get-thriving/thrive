"""Tests for loading a published journal, as anyone."""

import pytest
from jupiter.core.apps.journals.testing.builders import a_journal, journal_link
from jupiter.core.apps.journals.use_case.archive import (
    JournalArchiveArgs,
    JournalArchiveUseCase,
)
from jupiter.core.apps.journals.use_case.load_public import (
    JournalLoadPublicArgs,
    JournalLoadPublicUseCase,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.publish.sub.entity.external_id import PublishExternalId
from jupiter.core.common.sub.publish.testing.builders import (
    publish_entity,
    published_from_another_workspace,
)
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case_io import UseCaseResultBase


async def _load(world: World, external_id: PublishExternalId) -> UseCaseResultBase:
    return await world.execute(
        JournalLoadPublicUseCase,
        JournalLoadPublicArgs(external_id=external_id),
        as_user=AS_GUEST,
    )


async def test_a_published_journal_is_loaded_by_anyone(world: World) -> None:
    """With its note, but not the journals under it, its publishing or access."""
    monthly = await a_journal(world, period=RecurringTaskPeriod.MONTHLY)
    await a_journal(world)
    published = await publish_entity(world, journal_link(monthly), activate=True)

    result = await world.execute(
        JournalLoadPublicUseCase,
        JournalLoadPublicArgs(external_id=published.external_id),
        as_user=AS_GUEST,
    )

    assert result.journal.ref_id == monthly.ref_id
    assert result.note.owner == journal_link(monthly)
    assert result.sub_period_journals == []
    assert result.publish_entity is None
    assert result.access_status is None
    assert result.owner.ref_id == world.user_ref_id


async def test_a_draft_is_not_loaded(world: World) -> None:
    """Only one that was made live."""
    journal = await a_journal(world)
    draft = await publish_entity(world, journal_link(journal))

    with pytest.raises(InputValidationError, match="not active"):
        await _load(world, draft.external_id)


async def test_something_else_published_is_not_loaded(world: World) -> None:
    """A published chore is not a journal."""
    published = await publish_entity(world, activate=True)

    with pytest.raises(InputValidationError, match="does not refer to a journal"):
        await _load(world, published.external_id)


async def test_an_archived_journal_is_not_loaded(world: World) -> None:
    """Archiving it takes it away from the public."""
    journal = await a_journal(world)
    published = await publish_entity(world, journal_link(journal), activate=True)
    await world.execute(
        JournalArchiveUseCase, JournalArchiveArgs(ref_id=journal.ref_id)
    )

    with pytest.raises((EntityNotFoundError, InputValidationError)):
        await _load(world, published.external_id)


async def test_one_published_from_another_workspace_is_not_loaded(
    world: World,
) -> None:
    """Whatever the publishing says, only the workspace's own is shown."""

    async def theirs(u: EntityId) -> EntityLink:
        return journal_link(await a_journal(world, as_user=u))

    published = await published_from_another_workspace(world, theirs)

    with pytest.raises(InputValidationError, match="does not refer to a workspace"):
        await _load(world, published.external_id)
