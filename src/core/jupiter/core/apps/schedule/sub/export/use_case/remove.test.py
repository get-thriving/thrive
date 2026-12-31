"""Tests for removing a schedule export."""

import pytest
from jupiter.core.apps.schedule.sub.export.root import ScheduleExport
from jupiter.core.apps.schedule.sub.export.use_case.remove import (
    ScheduleExportRemoveArgs,
    ScheduleExportRemoveUseCase,
)
from jupiter.core.apps.schedule.testing.builders import (
    an_export,
    export_link,
    load_export,
    load_stream,
    the_first_stream,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.storage.repository import EntityNotFoundError


async def _remove(
    world: World, export: ScheduleExport, *, as_user: EntityId | None = None
) -> None:
    await world.execute(
        ScheduleExportRemoveUseCase,
        ScheduleExportRemoveArgs(ref_id=export.ref_id),
        as_user=as_user,
    )


async def test_an_export_is_removed_with_what_hangs_off_it(world: World) -> None:
    """Its tags and note go too, its streams stay."""
    export = await an_export(world)
    await dress_up(world, export_link(export), contact=False, location=False)

    await _remove(world, export)

    with pytest.raises(EntityNotFoundError):
        await load_export(world, export)
    hanging = await what_hangs_off(world, export_link(export))
    assert hanging["tag_links"] == []
    assert hanging["notes"] == []
    assert not (await load_stream(world, await the_first_stream(world))).archived


async def test_someone_else_cannot_remove_an_export(world: World) -> None:
    """Exports are not shared, so no one else reaches them."""
    bob = await another_user(world)
    export = await an_export(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _remove(world, export, as_user=bob)

    assert not (await load_export(world, export)).archived
