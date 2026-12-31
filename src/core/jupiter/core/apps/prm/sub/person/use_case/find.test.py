"""Tests for finding persons."""

from jupiter.core.apps.prm.sub.person.use_case.archive import (
    PersonArchiveArgs,
    PersonArchiveUseCase,
)
from jupiter.core.apps.prm.sub.person.use_case.find import (
    PersonFindArgs,
    PersonFindResult,
    PersonFindUseCase,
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
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.contacts.sub.contact.use_case.archive import (
    ContactArchiveArgs,
    ContactArchiveUseCase,
)
from jupiter.core.common.sub.contacts.sub.link.root import ContactLink
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


async def _find(
    world: World,
    *,
    everything: bool = False,
    allow_archived: bool = False,
    filter_person_ref_ids: list[EntityId] | None = None,
    as_user: EntityId | None = None,
) -> PersonFindResult:
    return await world.execute(
        PersonFindUseCase,
        PersonFindArgs(
            allow_archived=allow_archived,
            include_occasions=everything,
            include_circle_ref_ids=everything,
            include_notes=everything,
            include_occasion_time_event_blocks=everything,
            include_catch_up_inbox_tasks=everything,
            include_occasion_inbox_tasks=everything,
            include_tags=everything,
            filter_person_ref_ids=filter_person_ref_ids,
        ),
        as_user=as_user,
    )


def _names(result: PersonFindResult) -> set[str]:
    return {str(entry.contact.name) for entry in result.entries}


async def test_persons_are_found_with_what_was_asked_for(world: World) -> None:
    """Their contact and location always, the rest only when asked."""
    friends = await a_circle(world)
    grace = await a_person(
        world, catch_up_period=RecurringTaskPeriod.WEEKLY, circles=[friends]
    )
    await an_occasion(world, grace)
    await dress_up(world, person_link(grace), contact=False, note=False)
    await regen(world, grace)

    bare = await _find(world)
    full = await _find(world, everything=True)

    [entry] = full.entries
    assert str(entry.contact.name) == "Grace Hopper"
    assert entry.location is not None
    assert [str(tag.name) for tag in entry.tags] == ["home"]
    assert entry.circle_ref_ids == [friends.ref_id]
    assert [str(o.name) for o in entry.occasions] == ["Birthday"]
    assert entry.catch_up_inbox_tasks is not None
    assert len(entry.catch_up_inbox_tasks) == 1
    assert entry.occasion_inbox_tasks is not None
    assert len(entry.occasion_inbox_tasks) == 5
    assert entry.occasion_time_event_blocks is not None
    assert len(entry.occasion_time_event_blocks) == 5
    assert entry.access_status.access_level == AccessLevel.OWNER
    [bare_entry] = bare.entries
    assert bare_entry.occasions == []
    assert bare_entry.tags == []
    assert bare_entry.catch_up_inbox_tasks is None
    assert bare_entry.location is not None


async def test_persons_are_filtered_and_archived_ones_found_when_asked(
    world: World,
) -> None:
    """By their ids."""
    grace = await a_person(world)
    alan = await a_person(world, "Alan Turing")
    await world.execute(PersonArchiveUseCase, PersonArchiveArgs(ref_id=alan.ref_id))

    assert _names(await _find(world)) == {"Grace Hopper"}
    assert _names(await _find(world, allow_archived=True)) == {
        "Grace Hopper",
        "Alan Turing",
    }
    assert _names(
        await _find(world, allow_archived=True, filter_person_ref_ids=[grace.ref_id])
    ) == {"Grace Hopper"}


async def test_the_persons_shared_with_one_are_found_with_the_owners_circles(
    world: World,
) -> None:
    """The circles are those of the owner's PRM."""
    bob = await another_user(world)
    friends = await a_circle(world)
    grace = await a_person(world, circles=[friends])
    await a_person(world, "Alan Turing")
    await invite(world, person_link(grace), bob)

    result = await _find(world, everything=True, as_user=bob)

    [entry] = result.entries
    assert str(entry.contact.name) == "Grace Hopper"
    assert entry.circle_ref_ids == [friends.ref_id]
    assert entry.owner.ref_id == world.user_ref_id
    assert entry.access_status.access_level == AccessLevel.READER


async def test_an_archived_person_whose_contact_was_archived_after_is_found(
    world: World,
) -> None:
    """A contact can be archived once its person is."""
    grace = await a_person(world, "Grace")
    await world.execute(PersonArchiveUseCase, PersonArchiveArgs(ref_id=grace.ref_id))
    async with world.uow() as uow:
        (link,) = await uow.get_for(ContactLink).find_all_generic(
            parent_ref_id=None, allow_archived=True, owner=[person_link(grace)]
        )
    await world.execute(
        ContactArchiveUseCase, ContactArchiveArgs(ref_id=link.contacts_ref_ids[0])
    )

    result = await _find(world, allow_archived=True)

    (entry,) = result.entries
    assert entry.contact.archived


async def test_no_persons_are_found_in_an_empty_prm(world: World) -> None:
    """Nothing else is looked for."""
    assert (await _find(world, everything=True)).entries == []


async def test_a_person_comes_with_their_note_and_only_their_circles(
    world: World,
) -> None:
    """Not those of the persons left out by the filter."""
    friends = await a_circle(world)
    family = await a_circle(world, "Family")
    grace = await a_person(world, circles=[friends])
    await a_person(world, "Alan Turing", circles=[friends, family])
    await dress_up(world, person_link(grace), contact=False, location=False)

    [entry] = (
        await _find(world, everything=True, filter_person_ref_ids=[grace.ref_id])
    ).entries

    assert entry.circle_ref_ids == [friends.ref_id]
    assert entry.note is not None
