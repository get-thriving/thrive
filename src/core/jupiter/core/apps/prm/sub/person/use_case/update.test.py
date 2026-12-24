"""Tests for updating a person."""

from typing import Any

import pytest
from jupiter.core.apps.prm.sub.circle.use_case.archive import (
    CircleArchiveArgs,
    CircleArchiveUseCase,
)
from jupiter.core.apps.prm.sub.person.use_case.update import (
    PersonUpdateArgs,
    PersonUpdateResult,
    PersonUpdateUseCase,
)
from jupiter.core.apps.prm.testing.builders import (
    a_circle,
    a_person,
    circles_of,
    person_link,
    tasks_of,
)
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_due_at_day import RecurringTaskDueAtDay
from jupiter.core.common.recurring_task_due_at_month import RecurringTaskDueAtMonth
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.contact.root import ContactAlreadyExistsError
from jupiter.core.common.sub.contacts.sub.link.use_case.upsert import (
    ContactLinkUpsertArgs,
    ContactLinkUpsertUseCase,
)
from jupiter.core.common.sub.contacts.testing.builders import create_contact
from jupiter.core.common.sub.inbox_tasks.testing.builders import (
    inbox_task_collection_ref_id,
)
from jupiter.core.testing.world import World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction


async def _update(
    world: World,
    person_ref_id: EntityId,
    *,
    as_user: EntityId | None = None,
    **changes: Any,
) -> PersonUpdateResult:
    fields: dict[str, UpdateAction[Any]] = {
        name: UpdateAction.do_nothing()
        for name in (
            "name",
            "catch_up_period",
            "catch_up_eisen",
            "catch_up_difficulty",
            "catch_up_actionable_from_day",
            "catch_up_actionable_from_month",
            "catch_up_due_at_day",
            "catch_up_due_at_month",
            "schedulability",
            "scheduling_event_duration_mins",
            "scheduling_event_count",
            "circle_ref_ids",
        )
    }
    fields.update(
        {name: UpdateAction.change_to(value) for name, value in changes.items()}
    )
    return await world.execute(
        PersonUpdateUseCase,
        PersonUpdateArgs(ref_id=person_ref_id, **fields),
        as_user=as_user,
    )


async def test_a_rename_renames_the_contact_and_the_catch_ups(world: World) -> None:
    """The catch up tasks carry the name."""
    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.WEEKLY)

    result = await _update(world, grace.ref_id, name=ContactName("Grace Murray"))

    assert str(result.updated_contact.name) == "Grace Murray"
    [task] = result.updated_inbox_tasks
    assert "Grace Murray" in str(task.name)


async def test_a_rename_to_another_contacts_name_is_refused(world: World) -> None:
    """Two contacts do not share a name."""
    grace = await a_person(world)
    await create_contact(world, "Alan Turing")

    with pytest.raises(ContactAlreadyExistsError):
        await _update(world, grace.ref_id, name=ContactName("Alan Turing"))


async def test_dropping_the_catch_up_archives_its_tasks(world: World) -> None:
    """They are kept, archived."""
    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.WEEKLY)

    result = await _update(world, grace.ref_id, catch_up_period=None)

    assert result.updated_person.catch_up_params is None
    [task] = await tasks_of(world, person_link(grace))
    assert task.archived


async def test_a_new_period_reschedules_the_catch_ups(world: World) -> None:
    """The task becomes the month's."""
    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.WEEKLY)

    result = await _update(
        world, grace.ref_id, catch_up_period=RecurringTaskPeriod.MONTHLY
    )

    assert result.updated_person.catch_up_params is not None
    assert result.updated_person.catch_up_params.period == RecurringTaskPeriod.MONTHLY
    [task] = result.updated_inbox_tasks
    assert task.recurring_timeline == "2026,Q2,Jun"
    assert task.due_date == ADate.from_str("2026-06-30")


async def test_the_circles_are_changed_up_to_three(world: World) -> None:
    """Left and joined."""
    a, b, c, d = [await a_circle(world, name) for name in "ABCD"]
    grace = await a_person(world, circles=[a, b])

    await _update(world, grace.ref_id, circle_ref_ids=[b.ref_id, c.ref_id])

    assert await circles_of(world, grace) == {b.ref_id, c.ref_id}
    with pytest.raises(InputValidationError, match="at most 3 circles"):
        await _update(
            world, grace.ref_id, circle_ref_ids=[x.ref_id for x in (a, b, c, d)]
        )


async def test_a_writer_keeps_the_owners_circles_but_adds_only_theirs(
    world: World,
) -> None:
    """Those they may write; a reader cannot update at all."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    friends = await a_circle(world)
    family = await a_circle(world, "Family")
    grace = await a_person(world, circles=[friends])
    await invite(world, person_link(grace), bob, level=AccessLevel.WRITER)
    await invite(world, person_link(grace), carol)

    renamed = await _update(
        world,
        grace.ref_id,
        name=ContactName("Grace Murray"),
        circle_ref_ids=[friends.ref_id],
        as_user=bob,
    )
    assert str(renamed.updated_contact.name) == "Grace Murray"
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(
            world,
            grace.ref_id,
            circle_ref_ids=[friends.ref_id, family.ref_id],
            as_user=bob,
        )
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await _update(world, grace.ref_id, name=ContactName("G"), as_user=carol)
    assert await circles_of(world, grace) == {friends.ref_id}


async def test_a_writer_starting_catch_ups_makes_the_task_for_the_owner(
    world: World,
) -> None:
    """In the owner's workspace, where the person is."""
    bob = await another_user(world)
    grace = await a_person(world)
    await invite(world, person_link(grace), bob, level=AccessLevel.WRITER)

    await _update(
        world, grace.ref_id, as_user=bob, catch_up_period=RecurringTaskPeriod.WEEKLY
    )

    (task,) = await tasks_of(world, person_link(grace))
    assert task.inbox_task_collection.ref_id == await inbox_task_collection_ref_id(
        world
    )


async def test_a_catch_up_keeps_what_is_not_changed(world: World) -> None:
    """Its period, and every detail not given; or no catch up if none was set."""
    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.WEEKLY)
    ada = await a_person(world, "Ada Lovelace")

    changed = await _update(
        world,
        grace.ref_id,
        catch_up_eisen=Eisen.IMPORTANT,
        catch_up_difficulty=Difficulty.HARD,
        catch_up_actionable_from_day=RecurringTaskDueAtDay(1),
        catch_up_actionable_from_month=None,
        catch_up_due_at_day=RecurringTaskDueAtDay(5),
        catch_up_due_at_month=None,
    )
    kept = await _update(world, grace.ref_id, catch_up_eisen=None)
    still_none = await _update(world, ada.ref_id, catch_up_eisen=Eisen.IMPORTANT)

    params = changed.updated_person.catch_up_params
    assert params is not None
    assert params.period == RecurringTaskPeriod.WEEKLY
    assert (params.eisen, params.difficulty) == (Eisen.IMPORTANT, Difficulty.HARD)
    assert params.actionable_from_day == RecurringTaskDueAtDay(1)
    assert params.due_at_day == RecurringTaskDueAtDay(5)
    kept_params = kept.updated_person.catch_up_params
    assert kept_params is not None
    assert kept_params.eisen == Eisen.REGULAR
    assert kept_params.difficulty == Difficulty.HARD
    assert kept_params.due_at_day == RecurringTaskDueAtDay(5)
    assert still_none.updated_person.catch_up_params is None


async def test_a_yearly_catch_up_takes_a_month(world: World) -> None:
    """To be actionable from and due at; none falls back to the defaults."""
    grace = await a_person(world)

    result = await _update(
        world,
        grace.ref_id,
        catch_up_period=RecurringTaskPeriod.YEARLY,
        catch_up_difficulty=None,
        catch_up_actionable_from_month=RecurringTaskDueAtMonth(2),
        catch_up_due_at_month=RecurringTaskDueAtMonth(3),
    )

    params = result.updated_person.catch_up_params
    assert params is not None
    assert params.difficulty == Difficulty.EASY
    assert params.actionable_from_month == RecurringTaskDueAtMonth(2)
    assert params.due_at_month == RecurringTaskDueAtMonth(3)


async def test_a_person_without_a_contact_cannot_be_updated(world: World) -> None:
    """There is no name to change."""
    grace = await a_person(world)
    await world.execute(
        ContactLinkUpsertUseCase,
        ContactLinkUpsertArgs(owner=person_link(grace), contact_names=set()),
    )

    with pytest.raises(InputValidationError, match="does not have a linked contact"):
        await _update(world, grace.ref_id, name=ContactName("Grace Murray"))


async def test_circles_are_left_or_all_dropped(world: World) -> None:
    """Without joining any; an archived one cannot be kept."""
    a, b, c = [await a_circle(world, name) for name in "ABC"]
    grace = await a_person(world, circles=[a, b])

    await _update(world, grace.ref_id, circle_ref_ids=[b.ref_id])
    assert await circles_of(world, grace) == {b.ref_id}
    await _update(world, grace.ref_id, circle_ref_ids=[])
    assert await circles_of(world, grace) == set()

    await _update(world, grace.ref_id, circle_ref_ids=[a.ref_id])
    await world.execute(CircleArchiveUseCase, CircleArchiveArgs(ref_id=a.ref_id))
    with pytest.raises(InputValidationError, match="Some circles do not exist"):
        await _update(world, grace.ref_id, circle_ref_ids=[a.ref_id, c.ref_id])
