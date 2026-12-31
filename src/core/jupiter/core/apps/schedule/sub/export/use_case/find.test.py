"""Tests for finding schedule exports."""

from jupiter.core.apps.schedule.sub.export.root import ScheduleExport
from jupiter.core.apps.schedule.sub.export.use_case.archive import (
    ScheduleExportArchiveArgs,
    ScheduleExportArchiveUseCase,
)
from jupiter.core.apps.schedule.sub.export.use_case.find import (
    ScheduleExportFindArgs,
    ScheduleExportFindResult,
    ScheduleExportFindUseCase,
)
from jupiter.core.apps.schedule.testing.builders import (
    an_export,
    export_link,
    the_first_stream,
)
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    workspace_of,
)
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _find(
    world: World,
    *,
    include_notes: bool | None = None,
    include_tags: bool | None = None,
    allow_archived: bool | None = None,
    filter_ref_ids: list[EntityId] | None = None,
    as_user: EntityId | None = None,
) -> ScheduleExportFindResult:
    return await world.execute(
        ScheduleExportFindUseCase,
        ScheduleExportFindArgs(
            include_notes=include_notes,
            include_tags=include_tags,
            allow_archived=allow_archived,
            filter_ref_ids=filter_ref_ids,
        ),
        as_user=as_user,
    )


def _names(result: ScheduleExportFindResult) -> list[str]:
    return sorted(str(entry.schedule_export.name) for entry in result.entries)


async def _archive(world: World, export: ScheduleExport) -> None:
    await world.execute(
        ScheduleExportArchiveUseCase, ScheduleExportArchiveArgs(ref_id=export.ref_id)
    )


async def test_exports_are_found_with_what_hangs_off_them_when_asked(
    world: World,
) -> None:
    """Tags and notes only come along on request."""
    family = await an_export(world, name="Family")
    await an_export(world, name="Team")
    await dress_up(world, export_link(family), contact=False, location=False)

    bare = await _find(world)
    full = await _find(world, include_notes=True, include_tags=True)

    assert _names(bare) == ["Family", "Team"]
    assert all(entry.note is None and entry.tags == [] for entry in bare.entries)
    by_name = {str(entry.schedule_export.name): entry for entry in full.entries}
    assert [str(tag.name) for tag in by_name["Family"].tags] == ["home"]
    assert by_name["Family"].note is not None
    assert by_name["Team"].tags == []
    assert by_name["Team"].note is None


async def test_archived_exports_are_found_only_when_asked(world: World) -> None:
    """And a filter narrows them down."""
    family = await an_export(world, name="Family")
    team = await an_export(world, name="Team")
    await _archive(world, team)

    assert _names(await _find(world)) == ["Family"]
    assert _names(await _find(world, allow_archived=True)) == ["Family", "Team"]
    assert _names(
        await _find(world, allow_archived=True, filter_ref_ids=[team.ref_id])
    ) == ["Team"]
    assert _names(await _find(world, filter_ref_ids=[family.ref_id])) == ["Family"]


async def test_someone_else_does_not_find_them(world: World) -> None:
    """Exports are not shared."""
    bob = await another_user(world)
    await an_export(world, name="Family")
    bobs_first = await the_first_stream(world, await workspace_of(world, bob))
    await an_export(world, bobs_first, name="Bob's", as_user=bob)

    assert _names(await _find(world)) == ["Family"]
    assert _names(await _find(world, as_user=bob)) == ["Bob's"]
