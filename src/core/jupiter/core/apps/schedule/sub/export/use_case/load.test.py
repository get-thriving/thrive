"""Tests for loading a schedule export."""

import pytest
from jupiter.core.apps.schedule.sub.export.root import ScheduleExport
from jupiter.core.apps.schedule.sub.export.use_case.archive import (
    ScheduleExportArchiveArgs,
    ScheduleExportArchiveUseCase,
)
from jupiter.core.apps.schedule.sub.export.use_case.load import (
    ScheduleExportLoadArgs,
    ScheduleExportLoadResult,
    ScheduleExportLoadUseCase,
)
from jupiter.core.apps.schedule.testing.builders import an_export, export_link
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError


async def _load(
    world: World,
    export: ScheduleExport,
    *,
    allow_archived: bool | None = None,
    as_user: EntityId | None = None,
) -> ScheduleExportLoadResult:
    return await world.execute(
        ScheduleExportLoadUseCase,
        ScheduleExportLoadArgs(ref_id=export.ref_id, allow_archived=allow_archived),
        as_user=as_user,
    )


async def test_an_export_is_loaded_with_its_note_and_tags(world: World) -> None:
    """What hangs off it comes along."""
    export = await an_export(world)
    await dress_up(world, export_link(export), contact=False, location=False)

    result = await _load(world, export)

    assert result.schedule_export.ref_id == export.ref_id
    assert result.note is not None
    assert [str(tag.name) for tag in result.tags] == ["home"]


async def test_a_bare_export_has_no_note_or_tags(world: World) -> None:
    """Nothing hangs off it yet."""
    result = await _load(world, await an_export(world))

    assert result.note is None
    assert result.tags == []


async def test_an_archived_export_is_loaded_only_when_asked(world: World) -> None:
    """Otherwise it is not there."""
    export = await an_export(world)
    await world.execute(
        ScheduleExportArchiveUseCase, ScheduleExportArchiveArgs(ref_id=export.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await _load(world, export)
    assert (await _load(world, export, allow_archived=True)).schedule_export.archived


async def test_someone_else_cannot_load_an_export(world: World) -> None:
    """Exports are not shared: their public link is how others see them."""
    bob = await another_user(world)
    export = await an_export(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _load(world, export, as_user=bob)
