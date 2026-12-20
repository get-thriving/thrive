"""Tests for loading a schedule stream with what hangs off it."""

from jupiter.core.apps.schedule.sub.stream.service.load import ScheduleStreamLoadService
from jupiter.core.apps.schedule.testing.builders import a_stream, stream_link
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.crown_entity_reader import UnrestrictedCrownEntityReader
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World


async def test_a_bare_stream_is_loaded(world: World) -> None:
    """With nothing hanging off it, and no access asked about."""
    stream = await a_stream(world)

    async with world.uow() as uow:
        result = await ScheduleStreamLoadService().do_it(
            uow, stream, crown_entity_reader=UnrestrictedCrownEntityReader(uow)
        )

    assert result.schedule_stream == stream
    assert (result.note, result.tags, result.publish_entity) == (None, [], None)
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is None


async def test_a_stream_is_loaded_with_what_hangs_off_it(world: World) -> None:
    """And the access of whoever asks, the publishing left out if told."""
    stream = await a_stream(world)
    await dress_up(
        world, stream_link(stream), contact=False, location=False, publish=True
    )

    async with world.uow() as uow:
        result = await ScheduleStreamLoadService().do_it(
            uow,
            stream,
            crown_entity_reader=UnrestrictedCrownEntityReader(uow),
            user_ref_id=world.user_ref_id,
        )
        without_publishing = await ScheduleStreamLoadService().do_it(
            uow,
            stream,
            crown_entity_reader=UnrestrictedCrownEntityReader(uow),
            include_publish_entity=False,
        )

    assert result.note is not None
    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert result.publish_entity is not None
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER
    assert without_publishing.publish_entity is None
