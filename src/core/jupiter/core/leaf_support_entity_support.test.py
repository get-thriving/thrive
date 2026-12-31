"""Tests for the bases of the use cases on support entities, and their access checks.

A support entity (a note, a location, a link) has no grants of its own: it is
reached through the workspace it is in, or through the entity it is about. Each
base is tried through a use case built on it.
"""

from dataclasses import dataclass

import pytest
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import a_todo, invite
from jupiter.core.common.sub.locations.root import LocationDomain
from jupiter.core.common.sub.locations.sub.link.root import (
    ALLOWED_LOCATION_LINK_OWNER_TYPES,
)
from jupiter.core.common.sub.locations.sub.link.use_case.upsert import (
    LocationLinkUpsertUseCase,
)
from jupiter.core.common.sub.locations.sub.location.root import Location
from jupiter.core.common.sub.locations.sub.location.use_case.load import (
    LocationLoadUseCase,
)
from jupiter.core.common.sub.locations.testing.builders import create_location
from jupiter.core.common.sub.notes.collection import NoteCollection
from jupiter.core.common.sub.notes.root import ALLOWED_NOTE_OWNER_TYPES, Note
from jupiter.core.common.sub.notes.testing.builders import create_note
from jupiter.core.common.sub.notes.use_case.archive import NoteArchiveUseCase
from jupiter.core.common.sub.notes.use_case.create import NoteCreateUseCase
from jupiter.core.common.sub.notes.use_case.load import NoteLoadUseCase
from jupiter.core.common.sub.notes.use_case.remove import NoteRemoveUseCase
from jupiter.core.common.sub.notes.use_case.update import NoteUpdateUseCase
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


@dataclass(frozen=True)
class _Setup:
    bob: EntityId
    bobs_workspace: EntityId
    cat: EntityId
    cats_workspace: EntityId
    todo: EntityLink
    note: Note
    location: Location


async def _setup(world: World) -> _Setup:
    """Ann's todo, with a note, written by Bob and read by Cat; Ann's location."""
    bob, bobs_workspace = await world.sign_up(EmailAddress("bob@example.com"))
    cat, cats_workspace = await world.sign_up(EmailAddress("cat@example.com"))
    todo = await a_todo(world)
    note = await create_note(world, todo)
    location = await create_location(world)
    await invite(world, todo, bob, level=AccessLevel.WRITER)
    await invite(world, todo, cat)
    return _Setup(bob, bobs_workspace, cat, cats_workspace, todo, note, location)


_LOADS_IN_PLACE = [
    LocationLoadUseCase,
    NoteLoadUseCase,
    NoteUpdateUseCase,
    NoteArchiveUseCase,
    NoteRemoveUseCase,
]


@pytest.mark.parametrize("use_case_type", _LOADS_IN_PLACE)
async def test_a_support_entity_is_loaded_in_the_callers_workspace(
    world: World,
    use_case_type: type[
        LocationLoadUseCase
        | NoteLoadUseCase
        | NoteUpdateUseCase
        | NoteArchiveUseCase
        | NoteRemoveUseCase
    ],
) -> None:
    """With its trunk; not from another workspace."""
    setup = await _setup(world)
    use_case = world.use_case(use_case_type)

    async with world.uow() as uow:
        domain = await use_case.load_parent(uow, LocationDomain, world.workspace_ref_id)
        parent, location = await use_case.load_in_parent(
            uow, LocationDomain, Location, setup.location.ref_id, world.workspace_ref_id
        )
        with pytest.raises(UserNotAllowedAccessToEntityError):
            await use_case.load_in_parent(
                uow,
                LocationDomain,
                Location,
                setup.location.ref_id,
                setup.bobs_workspace,
            )

    assert parent == domain
    assert location.ref_id == setup.location.ref_id


@pytest.mark.parametrize("use_case_type", _LOADS_IN_PLACE)
async def test_a_support_entity_is_loaded_through_what_it_is_about(
    world: World,
    use_case_type: type[
        LocationLoadUseCase
        | NoteLoadUseCase
        | NoteUpdateUseCase
        | NoteArchiveUseCase
        | NoteRemoveUseCase
    ],
) -> None:
    """By who it is shared with, at the level asked for."""
    setup = await _setup(world)
    use_case = world.use_case(use_case_type)

    async with world.uow() as uow:
        collection, note = await use_case.load_for_owner(
            uow,
            NoteCollection,
            Note,
            setup.note.ref_id,
            setup.bob,
            setup.bobs_workspace,
            ALLOWED_NOTE_OWNER_TYPES,
            AccessLevel.WRITER,
        )
        with pytest.raises(UserNotAllowedAccessToEntityError):
            await use_case.load_for_owner(
                uow,
                NoteCollection,
                Note,
                setup.note.ref_id,
                setup.cat,
                setup.cats_workspace,
                ALLOWED_NOTE_OWNER_TYPES,
                AccessLevel.WRITER,
            )

    assert note.ref_id == setup.note.ref_id
    assert note.parent_ref_id == collection.ref_id


@pytest.mark.parametrize(
    "use_case_type", [LocationLinkUpsertUseCase, NoteCreateUseCase]
)
async def test_making_a_support_entity_checks_what_it_is_about(
    world: World,
    use_case_type: type[LocationLinkUpsertUseCase | NoteCreateUseCase],
) -> None:
    """For writer access by default, and finds the workspace it goes in."""
    setup = await _setup(world)
    use_case = world.use_case(use_case_type)

    async with world.uow() as uow:
        collection = await use_case.load_parent(
            uow, NoteCollection, world.workspace_ref_id
        )
        workspace_ref_id = await use_case.check_owner_and_find_workspace(
            uow,
            setup.bob,
            setup.bobs_workspace,
            setup.todo,
            ALLOWED_LOCATION_LINK_OWNER_TYPES,
        )
        read_workspace_ref_id = await use_case.check_owner_and_find_workspace(
            uow,
            setup.cat,
            setup.cats_workspace,
            setup.todo,
            ALLOWED_LOCATION_LINK_OWNER_TYPES,
            access_level=AccessLevel.READER,
        )
        with pytest.raises(UserNotAllowedAccessToEntityError):
            await use_case.check_owner_and_find_workspace(
                uow,
                setup.cat,
                setup.cats_workspace,
                setup.todo,
                ALLOWED_LOCATION_LINK_OWNER_TYPES,
            )
        with pytest.raises(UserNotAllowedAccessToEntityError):
            await use_case.check_owner_and_find_workspace(
                uow,
                setup.bob,
                setup.bobs_workspace,
                setup.todo,
                ALLOWED_LOCATION_LINK_OWNER_TYPES,
                require_in_caller_workspace=True,
            )

    assert collection.ref_id == setup.note.parent_ref_id
    assert workspace_ref_id == read_workspace_ref_id == world.workspace_ref_id


async def test_creating_loads_the_entity_it_is_about(world: World) -> None:
    """With the workspace it is in, for who may write it."""
    setup = await _setup(world)
    use_case = world.use_case(NoteCreateUseCase)

    async with world.uow() as uow:
        todo, workspace_ref_id = await use_case.load_owner_entity(
            uow, setup.bob, TodoTask, setup.todo.ref_id
        )
        found = await use_case.find_entity_workspace(uow, todo)
        with pytest.raises(UserNotAllowedAccessToEntityError):
            await use_case.load_owner_entity(
                uow, setup.cat, TodoTask, setup.todo.ref_id
            )
        _, for_reader = await use_case.load_owner_entity(
            uow, setup.cat, TodoTask, setup.todo.ref_id, AccessLevel.READER
        )

    assert todo.ref_id == setup.todo.ref_id
    assert workspace_ref_id == found == for_reader == world.workspace_ref_id
