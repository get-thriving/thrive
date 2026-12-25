"""Tests for loading a person."""

import pytest
from jupiter.core.apps.prm.sub.person.use_case.archive import (
    PersonArchiveArgs,
    PersonArchiveUseCase,
)
from jupiter.core.apps.prm.sub.person.use_case.load import (
    PersonLoadArgs,
    PersonLoadUseCase,
)
from jupiter.core.apps.prm.testing.builders import (
    a_circle,
    a_person,
    an_occasion,
    person_link,
    regen,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.contacts.sub.contact.use_case.archive import (
    ContactArchiveArgs,
    ContactArchiveUseCase,
)
from jupiter.core.common.sub.contacts.sub.link.root import ContactLinkRepository
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError
from jupiter.framework.use_case import UnavailableForContextError


def _args(
    ref_id: EntityId,
    *,
    allow_archived: bool = False,
    catch_up_offset: int | None = None,
    occasion_offset: int | None = None,
) -> PersonLoadArgs:
    return PersonLoadArgs(
        ref_id=ref_id,
        allow_archived=allow_archived,
        catch_up_task_retrieve_offset=catch_up_offset,
        occasion_task_retrieve_offset=occasion_offset,
    )


async def test_a_person_is_loaded_with_what_they_have(world: World) -> None:
    """Their contact, circles, occasions and tasks."""
    friends = await a_circle(world)
    grace = await a_person(
        world, catch_up_period=RecurringTaskPeriod.WEEKLY, circles=[friends]
    )
    await an_occasion(world, grace)
    await regen(world, grace)

    result = await world.execute(PersonLoadUseCase, _args(grace.ref_id))

    assert str(result.contact.name) == "Grace Hopper"
    assert [c.ref_id for c in result.circles] == [friends.ref_id]
    assert [str(o.name) for o in result.occasions] == ["Birthday"]
    assert result.catch_up_tasks_total_cnt == 1
    assert result.occasion_tasks_total_cnt == 5
    assert len(result.occasion_time_event_blocks) == 5
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.OWNER


async def test_negative_offsets_are_refused(world: World) -> None:
    """For either list of tasks."""
    grace = await a_person(world)

    with pytest.raises(InputValidationError, match="catch_up"):
        await world.execute(PersonLoadUseCase, _args(grace.ref_id, catch_up_offset=-1))
    with pytest.raises(InputValidationError, match="occasion"):
        await world.execute(PersonLoadUseCase, _args(grace.ref_id, occasion_offset=-1))


async def test_an_archived_person_is_loaded_when_asked_with_their_occasions(
    world: World,
) -> None:
    """Archived with them."""
    grace = await a_person(world)
    await an_occasion(world, grace)
    await world.execute(PersonArchiveUseCase, PersonArchiveArgs(ref_id=grace.ref_id))

    with pytest.raises(EntityNotFoundError):
        await world.execute(PersonLoadUseCase, _args(grace.ref_id))
    result = await world.execute(
        PersonLoadUseCase, _args(grace.ref_id, allow_archived=True)
    )

    assert result.person.archived
    assert [o.archived for o in result.occasions] == [True]


async def test_an_archived_person_whose_contact_was_archived_after_loads(
    world: World,
) -> None:
    """The contact is shown, archived."""
    grace = await a_person(world)
    await world.execute(PersonArchiveUseCase, PersonArchiveArgs(ref_id=grace.ref_id))
    async with world.uow() as uow:
        link = await uow.get(ContactLinkRepository).load_optional_for_owner(
            person_link(grace)
        )
    assert link is not None
    await world.execute(
        ContactArchiveUseCase, ContactArchiveArgs(ref_id=link.contacts_ref_ids[0])
    )

    result = await world.execute(
        PersonLoadUseCase, _args(grace.ref_id, allow_archived=True)
    )

    assert result.contact.archived


async def test_a_reader_loads_a_shared_person_a_stranger_cannot(world: World) -> None:
    """The reader sees whose they are."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    grace = await a_person(world)
    await invite(world, person_link(grace), bob)

    result = await world.execute(PersonLoadUseCase, _args(grace.ref_id), as_user=bob)

    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.access_level == AccessLevel.READER
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(PersonLoadUseCase, _args(grace.ref_id), as_user=carol)


async def test_the_prm_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    grace = await a_person(world)
    await world.set_workspace_feature(WorkspaceFeature.PRM, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(PersonLoadUseCase, _args(grace.ref_id))
