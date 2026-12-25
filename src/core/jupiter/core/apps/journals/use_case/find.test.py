"""Tests for finding journals."""

from jupiter.core.apps.journals.testing.builders import (
    a_journal,
    generated_journals,
    journal_link,
)
from jupiter.core.apps.journals.use_case.archive import (
    JournalArchiveArgs,
    JournalArchiveUseCase,
)
from jupiter.core.apps.journals.use_case.find import (
    JournalFindArgs,
    JournalFindResult,
    JournalFindUseCase,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _find(
    world: World,
    *,
    allow_archived: bool = False,
    include: bool = False,
    filter_ref_ids: list[EntityId] | None = None,
    as_user: EntityId | None = None,
) -> JournalFindResult:
    return await world.execute(
        JournalFindUseCase,
        JournalFindArgs(
            allow_archived=allow_archived,
            include_notes=include,
            include_journal_stats=include,
            include_writing_tasks=include,
            include_tags=include,
            filter_ref_ids=filter_ref_ids,
        ),
        as_user=as_user,
    )


async def test_the_journals_are_found_bare_by_default(world: World) -> None:
    """With their owner and the access of who asks, nothing else."""
    journal = await a_journal(world)

    result = await _find(world)

    [entry] = result.entries
    assert entry.journal.ref_id == journal.ref_id
    assert entry.note is None
    assert entry.journal_stats is None
    assert entry.writing_task is None
    assert entry.tags == []
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status.access_level == AccessLevel.OWNER


async def test_what_hangs_off_them_comes_when_asked(world: World) -> None:
    """Note, stats, writing task and tags."""
    [generated] = await generated_journals(world)
    written = await a_journal(world, "2026-06-01")
    await dress_up(
        world, journal_link(written), contact=False, location=False, note=False
    )

    result = await _find(world, include=True)

    by_id = {entry.journal.ref_id: entry for entry in result.entries}
    assert by_id[generated.ref_id].writing_task is not None
    assert by_id[generated.ref_id].tags == []
    assert by_id[written.ref_id].writing_task is None
    assert [str(tag.name) for tag in by_id[written.ref_id].tags] == ["home"]
    for entry in result.entries:
        assert entry.note is not None
        assert entry.note.owner == journal_link(entry.journal)
        assert entry.journal_stats is not None


async def test_archived_journals_are_found_when_asked(world: World) -> None:
    """And only the ones asked for when some are."""
    archived = await a_journal(world)
    kept = await a_journal(world, "2026-06-22")
    other = await a_journal(world, "2026-06-29")
    await world.execute(
        JournalArchiveUseCase, JournalArchiveArgs(ref_id=archived.ref_id)
    )

    live = await _find(world)
    everything = await _find(world, allow_archived=True)
    some = await _find(world, filter_ref_ids=[kept.ref_id, archived.ref_id])

    assert {it.journal.ref_id for it in live.entries} == {kept.ref_id, other.ref_id}
    assert len(everything.entries) == 3
    assert [it.journal.ref_id for it in some.entries] == [kept.ref_id]


async def test_a_shared_journal_is_found_by_who_it_is_shared_with(
    world: World,
) -> None:
    """With its owner, and only that one of the owner's."""
    bob = await another_user(world)
    shared = await a_journal(world)
    await a_journal(world, "2026-06-22")
    await invite(world, journal_link(shared), bob)

    result = await _find(world, include=True, as_user=bob)

    [entry] = result.entries
    assert entry.journal.ref_id == shared.ref_id
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status.access_level == AccessLevel.READER
    assert entry.note is not None


async def test_nothing_is_found_when_there_are_no_journals(world: World) -> None:
    """An empty list."""
    assert (await _find(world, include=True)).entries == []
