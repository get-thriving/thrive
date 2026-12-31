"""Tests for updating a schedule export."""

import pytest
from jupiter.core.apps.schedule.sub.export.name import ScheduleExportName
from jupiter.core.apps.schedule.sub.export.root import ScheduleExport
from jupiter.core.apps.schedule.sub.export.use_case.update import (
    ScheduleExportUpdateArgs,
    ScheduleExportUpdateUseCase,
)
from jupiter.core.apps.schedule.sub.stream.use_case.archive import (
    ScheduleStreamArchiveArgs,
    ScheduleStreamArchiveUseCase,
)
from jupiter.core.apps.schedule.testing.builders import (
    a_stream,
    an_export,
    load_export,
    stream_link,
    the_first_stream,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction


async def _update(
    world: World,
    export: ScheduleExport,
    *,
    name: str | None = None,
    stream_ref_ids: list[EntityId] | None = None,
    as_user: EntityId | None = None,
) -> ScheduleExport:
    result = await world.execute(
        ScheduleExportUpdateUseCase,
        ScheduleExportUpdateArgs(
            ref_id=export.ref_id,
            name=(
                UpdateAction.change_to(ScheduleExportName(name))
                if name is not None
                else UpdateAction.do_nothing()
            ),
            schedule_stream_ref_ids=(
                UpdateAction.change_to(stream_ref_ids)
                if stream_ref_ids is not None
                else UpdateAction.do_nothing()
            ),
        ),
        as_user=as_user,
    )
    return result.updated_schedule_export


async def test_an_export_is_renamed_and_its_streams_changed(world: World) -> None:
    """Each on its own, and its public id stays."""
    first = await the_first_stream(world)
    work = await a_stream(world)
    export = await an_export(world)

    await _update(world, export, name="Family")
    renamed = await load_export(world, export)
    await _update(world, export, stream_ref_ids=[work.ref_id, first.ref_id])
    restreamed = await load_export(world, export)

    assert str(renamed.name) == "Family"
    assert renamed.schedule_stream_ref_ids == [first.ref_id]
    assert str(restreamed.name) == "Family"
    assert restreamed.schedule_stream_ref_ids == [work.ref_id, first.ref_id]
    assert restreamed.external_id == export.external_id


async def test_an_export_keeps_at_least_one_stream(world: World) -> None:
    """Emptying it is refused."""
    export = await an_export(world)

    with pytest.raises(InputValidationError, match="At least one"):
        await _update(world, export, stream_ref_ids=[])


async def test_an_archived_stream_is_not_put_in(world: World) -> None:
    """Only live streams go in."""
    work = await a_stream(world)
    export = await an_export(world)
    await world.execute(
        ScheduleStreamArchiveUseCase, ScheduleStreamArchiveArgs(ref_id=work.ref_id)
    )

    with pytest.raises(InputValidationError, match="not found or are archived"):
        await _update(world, export, stream_ref_ids=[work.ref_id])


async def test_a_stream_of_another_workspace_is_not_put_in(world: World) -> None:
    """Not even one shared with the owner for writing."""
    bob = await another_user(world)
    bobs_stream = await a_stream(world, "Bob's", as_user=bob)
    await invite(
        world,
        stream_link(bobs_stream),
        world.user_ref_id,
        level=AccessLevel.WRITER,
        as_user=bob,
    )
    export = await an_export(world)

    with pytest.raises(InputValidationError, match="Bob's are not in the workspace"):
        await _update(world, export, stream_ref_ids=[bobs_stream.ref_id])


async def test_someone_else_cannot_update_an_export(world: World) -> None:
    """Exports are not shared, so no one else reaches them."""
    bob = await another_user(world)
    export = await an_export(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, export, name="Mine", as_user=bob)
