"""Tests for creating a person."""

import pytest
from jupiter.core.apps.prm.sub.circle.use_case.archive import (
    CircleArchiveArgs,
    CircleArchiveUseCase,
)
from jupiter.core.apps.prm.testing.builders import (
    a_circle,
    a_person,
    circles_of,
    person_link,
    tasks_of,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, status_of
from jupiter.core.common.sub.contacts.sub.contact.root import Contact
from jupiter.core.common.sub.contacts.sub.link.root import ContactLinkRepository
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.world import World
from jupiter.core.users.testing.timezones import spend_the_evening_in_new_york
from jupiter.framework.base.adate import ADate
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_person_is_made_with_a_contact_of_their_name(world: World) -> None:
    """Owned by whoever made them, with no catch up by default."""
    grace = await a_person(world)

    async with world.uow() as uow:
        link = await uow.get(ContactLinkRepository).load_optional_for_owner(
            person_link(grace)
        )
        assert link is not None
        contact = await uow.get_for(Contact).load_by_id(link.contacts_ref_ids[0])
    status = await status_of(world, person_link(grace), world.user_ref_id)

    assert str(contact.name) == "Grace Hopper"
    assert grace.catch_up_params is None
    assert status is not None
    assert status.access_level == AccessLevel.OWNER
    assert await tasks_of(world, person_link(grace)) == []


async def test_a_catch_up_gives_a_task_right_away(world: World) -> None:
    """For the period it is in."""
    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.WEEKLY)

    [task] = await tasks_of(world, person_link(grace))

    assert grace.catch_up_params is not None
    assert grace.catch_up_params.period == RecurringTaskPeriod.WEEKLY
    assert "Grace Hopper" in str(task.name)


async def test_a_person_is_made_once(world: World) -> None:
    """Though their contact may be there already."""
    await a_person(world)

    with pytest.raises(InputValidationError, match="Person already exists"):
        await a_person(world)


async def test_a_person_goes_in_up_to_three_of_ones_circles(world: World) -> None:
    """Not in a fourth, nor in another's."""
    bob = await another_user(world)
    circles = [await a_circle(world, name) for name in ("A", "B", "C", "D")]
    bobs = await a_circle(world, "Bob's", as_user=bob)

    grace = await a_person(world, circles=circles[:3])

    assert await circles_of(world, grace) == {c.ref_id for c in circles[:3]}
    with pytest.raises(InputValidationError, match="at most 3 circles"):
        await a_person(world, "Alan Turing", circles=circles)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await a_person(world, "Alan Turing", circles=[bobs])


async def test_the_prm_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    await world.set_workspace_feature(WorkspaceFeature.PRM, False)

    with pytest.raises(UnavailableForContextError):
        await a_person(world)


async def test_a_person_cannot_go_in_an_archived_circle(world: World) -> None:
    """Only in a live one."""
    old_friends = await a_circle(world, "Old friends")
    await world.execute(
        CircleArchiveUseCase, CircleArchiveArgs(ref_id=old_friends.ref_id)
    )

    with pytest.raises(InputValidationError, match="circles do not exist"):
        await a_person(world, circles=[old_friends])


async def test_the_first_catch_up_is_for_the_day_of_the_user(world: World) -> None:
    """Not the one it already is in UTC."""
    await spend_the_evening_in_new_york(world)

    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.DAILY)

    [task] = await tasks_of(world, person_link(grace))
    assert task.due_date == ADate.from_str("2026-06-30")
