"""Tests for creating a schedule export."""

import pytest
from jupiter.core.apps.schedule.sub.export.name import ScheduleExportName
from jupiter.core.apps.schedule.sub.export.root import ScheduleExport
from jupiter.core.apps.schedule.sub.export.use_case.create import (
    ScheduleExportCreateArgs,
    ScheduleExportCreateUseCase,
)
from jupiter.core.apps.schedule.sub.stream.use_case.archive import (
    ScheduleStreamArchiveArgs,
    ScheduleStreamArchiveUseCase,
)
from jupiter.core.apps.schedule.testing.builders import (
    a_stream,
    load_export,
    stream_link,
    the_first_stream,
    the_schedule_domain,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import UnavailableForContextError


async def _create(
    world: World,
    stream_ref_ids: list[EntityId],
    *,
    name: str = "Shared calendar",
    as_user: EntityId | None = None,
) -> ScheduleExport:
    result = await world.execute(
        ScheduleExportCreateUseCase,
        ScheduleExportCreateArgs(
            name=ScheduleExportName(name), schedule_stream_ref_ids=stream_ref_ids
        ),
        as_user=as_user,
    )
    return result.new_schedule_export


async def test_an_export_of_some_streams_is_created(world: World) -> None:
    """In the workspace's schedule, with a public id of its own."""
    first = await the_first_stream(world)
    work = await a_stream(world)

    export = await _create(world, [first.ref_id, work.ref_id])

    stored = await load_export(world, export)
    assert str(stored.name) == "Shared calendar"
    assert stored.schedule_stream_ref_ids == [first.ref_id, work.ref_id]
    assert stored.schedule_domain.ref_id == (await the_schedule_domain(world)).ref_id
    assert stored.external_id


async def test_an_export_needs_a_stream(world: World) -> None:
    """An empty calendar is no use to anyone."""
    with pytest.raises(InputValidationError, match="At least one"):
        await _create(world, [])


async def test_a_missing_or_archived_stream_is_refused(world: World) -> None:
    """Only live streams go in."""
    work = await a_stream(world)
    await world.execute(
        ScheduleStreamArchiveUseCase, ScheduleStreamArchiveArgs(ref_id=work.ref_id)
    )

    with pytest.raises(InputValidationError, match="not found or are archived"):
        await _create(world, [work.ref_id])
    with pytest.raises(EntityNotFoundError):
        await _create(world, [EntityId("9999")])


async def test_a_stream_shared_from_another_workspace_is_not_exported(
    world: World,
) -> None:
    """Even by a writer: the export would publish someone else's calendar."""
    bob = await another_user(world)
    work = await a_stream(world)
    await invite(world, stream_link(work), bob, level=AccessLevel.WRITER)

    with pytest.raises(InputValidationError, match="Work are not in the workspace"):
        await _create(world, [work.ref_id], as_user=bob)


async def test_a_reader_or_a_stranger_cannot_export_a_stream(world: World) -> None:
    """Putting a stream in an export takes writing to it."""
    bob = await another_user(world)
    grace = await another_user(world, "Grace", "grace@example.com")
    work = await a_stream(world)
    await invite(world, stream_link(work), bob, level=AccessLevel.READER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _create(world, [work.ref_id], as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _create(world, [work.ref_id], as_user=grace)


async def test_no_export_is_created_without_the_schedule(world: World) -> None:
    """The feature has to be on."""
    first = await the_first_stream(world)
    await world.set_workspace_feature(WorkspaceFeature.SCHEDULE, False)

    with pytest.raises(UnavailableForContextError):
        await _create(world, [first.ref_id])
