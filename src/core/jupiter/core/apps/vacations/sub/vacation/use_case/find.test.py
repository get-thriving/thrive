"""Tests for finding vacations."""

from typing import Any

from jupiter.core.apps.vacations.sub.vacation.use_case.archive import (
    VacationArchiveArgs,
    VacationArchiveUseCase,
)
from jupiter.core.apps.vacations.sub.vacation.use_case.find import (
    VacationFindArgs,
    VacationFindResult,
    VacationFindUseCase,
)
from jupiter.core.apps.vacations.testing.builders import a_vacation, vacation_link
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _find(
    world: World, *, as_user: EntityId | None = None, **overrides: Any
) -> VacationFindResult:
    fields: dict[str, Any] = {
        "allow_archived": None,
        "include_notes": None,
        "include_time_event_blocks": None,
        "include_tags": None,
        "filter_ref_ids": None,
    }
    fields.update(overrides)
    return await world.execute(
        VacationFindUseCase, VacationFindArgs(**fields), as_user=as_user
    )


def _names(result: VacationFindResult) -> list[str]:
    return sorted(str(entry.vacation.name) for entry in result.entries)


async def test_nothing_is_found_when_there_are_no_vacations(world: World) -> None:
    """An empty list."""
    assert (await _find(world)).entries == []


async def test_vacations_are_found_with_their_contacts_and_places(
    world: World,
) -> None:
    """Those always come; the note, days and tags only when asked for."""
    created = await a_vacation(world)
    await dress_up(world, vacation_link(created.new_vacation))

    result = await _find(world)

    (entry,) = result.entries
    assert entry.vacation == created.new_vacation
    assert [str(contact.name) for contact in entry.contacts] == ["Grace"]
    assert [str(location.name) for location in entry.locations] == ["Big Ben"]
    assert entry.tags == []
    assert entry.note is None
    assert entry.time_event_block is None
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status.access_level == AccessLevel.OWNER


async def test_what_hangs_off_them_comes_when_asked_for(world: World) -> None:
    """Note, days and tags, for those that have them."""
    dressed = await a_vacation(world, "Dressed")
    await dress_up(world, vacation_link(dressed.new_vacation))
    await a_vacation(world, "Bare")

    result = await _find(
        world, include_notes=True, include_time_event_blocks=True, include_tags=True
    )

    by_name = {str(entry.vacation.name): entry for entry in result.entries}
    assert by_name["Dressed"].note is not None
    assert by_name["Dressed"].time_event_block == dressed.new_time_event_block
    assert [str(tag.name) for tag in by_name["Dressed"].tags] == ["home"]
    assert by_name["Bare"].note is None
    assert by_name["Bare"].time_event_block is not None
    assert by_name["Bare"].tags == []
    assert by_name["Bare"].contacts == []
    assert by_name["Bare"].locations == []


async def test_archived_vacations_are_found_only_when_asked_for(world: World) -> None:
    """Otherwise they are left out."""
    gone = await a_vacation(world, "Gone")
    await a_vacation(world, "Kept")
    await world.execute(
        VacationArchiveUseCase, VacationArchiveArgs(ref_id=gone.new_vacation.ref_id)
    )

    assert _names(await _find(world)) == ["Kept"]
    assert _names(await _find(world, allow_archived=True)) == ["Gone", "Kept"]


async def test_vacations_are_found_by_id(world: World) -> None:
    """Only those named."""
    first = await a_vacation(world, "First")
    await a_vacation(world, "Second")

    result = await _find(world, filter_ref_ids=[first.new_vacation.ref_id])

    assert _names(result) == ["First"]


async def test_another_users_vacations_are_found_once_shared(world: World) -> None:
    """Not before, and with the access they were given."""
    bob = await another_user(world)
    created = await a_vacation(world)

    assert (await _find(world, as_user=bob)).entries == []

    await invite(world, vacation_link(created.new_vacation), bob)

    (entry,) = (await _find(world, as_user=bob)).entries
    assert entry.vacation.ref_id == created.new_vacation.ref_id
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status.access_level == AccessLevel.READER
