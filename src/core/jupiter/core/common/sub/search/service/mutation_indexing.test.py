"""Tests for indexing for search what one mutation did."""

import pytest
from jupiter.core.apps.big_plans.sub.milestones.use_case.remove import (
    BigPlanMilestoneRemoveArgs,
    BigPlanMilestoneRemoveUseCase,
)
from jupiter.core.apps.big_plans.testing.builders import a_big_plan
from jupiter.core.apps.big_plans.testing.builders import (
    a_milestone as a_big_plan_milestone,
)
from jupiter.core.apps.chores.use_case.remove import ChoreRemoveArgs, ChoreRemoveUseCase
from jupiter.core.apps.prm.sub.person.use_case.create import (
    PersonCreateArgs,
    PersonCreateUseCase,
)
from jupiter.core.common.sub.access.testing.builders import (
    a_todo,
    another_user,
    invite,
)
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.contact.use_case.update import (
    ContactUpdateArgs,
    ContactUpdateUseCase,
)
from jupiter.core.common.sub.locations.sub.location.name import LocationName
from jupiter.core.common.sub.locations.sub.location.use_case.update import (
    LocationUpdateArgs,
    LocationUpdateUseCase,
)
from jupiter.core.common.sub.search.service.mutation_indexing import (
    mutation_produces_search_indexing_work,
    workspace_ref_id_from_events,
)
from jupiter.core.common.sub.search.testing.builders import (
    a_chore_named,
    a_linked_chore,
    clear_queue,
    index_what_was_queued,
    link_everything_to,
    mutation_indexing_service,
    names_in,
    search_for,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.event import EventKind
from jupiter.framework.mutation_inovcation.entity_event import MutationEntityEvent
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME
from jupiter.framework.update_action import UpdateAction


def _event(
    entity_type: str,
    kind: EventKind = EventKind.CREATE,
    ref_id: str = "5",
    context_str: str = "user:1+workspace:2",
) -> MutationEntityEvent:
    return MutationEntityEvent(
        entity_type=entity_type,
        entity_ref_id=EntityId(ref_id),
        entity_version=1,
        kind=kind,
        name="Created",
        trace_id=TraceId.new(),
        mutation_id=MutationId.new(),
        timestamp=DEFAULT_TEST_TIME,
        session_index=0,
        source="web",
        context_str=context_str,
        data="{}",
    )


@pytest.mark.parametrize(
    "event",
    [
        _event("AccessGrant", EventKind.REMOVED),
        _event("Chore"),
        _event("Chore", EventKind.REMOVED),
        _event("Note"),
        _event("TagLink", EventKind.UPDATE),
        _event("Location", EventKind.ARCHIVE),
        _event("Contact"),
    ],
)
def test_some_events_are_work_for_search(event: MutationEntityEvent) -> None:
    """Changes to what is indexed, to what is indexed with it, and who sees it."""
    assert mutation_produces_search_indexing_work([event])


@pytest.mark.parametrize(
    "event",
    [
        _event("SearchDomain"),
        _event("EmailTask"),
        _event("TagLink", EventKind.REMOVED),
        _event("Workspace", EventKind.REMOVED),
        _event("HomeTab"),
    ],
)
def test_other_events_are_not(event: MutationEntityEvent) -> None:
    """What is not indexed, never is, or is not for search to take out."""
    assert not mutation_produces_search_indexing_work([event])


def test_a_mutation_is_for_the_workspace_in_its_context() -> None:
    """Which all its events share."""
    events = [_event("Chore", context_str="user:1+workspace:7")]

    assert workspace_ref_id_from_events(events) == EntityId("7")


def test_a_guest_mutation_is_for_the_workspace_it_made() -> None:
    """There was none when it began."""
    events = [
        _event("User", context_str="guest"),
        _event("Workspace", EventKind.REMOVED, "8", context_str="guest"),
        _event("Workspace", ref_id="9", context_str="guest"),
    ]

    assert workspace_ref_id_from_events(events) == EntityId("9")


def test_a_guest_mutation_that_made_no_workspace_has_none() -> None:
    """Nor does a mutation that did nothing."""
    with pytest.raises(ValueError, match="did not create a workspace"):
        workspace_ref_id_from_events([_event("User", context_str="guest")])
    with pytest.raises(ValueError, match="empty mutation events"):
        workspace_ref_id_from_events([])


async def test_an_entity_made_is_indexed(world: World) -> None:
    """For its owner to find."""
    await clear_queue(world)
    await a_chore_named(world, "Books")

    await index_what_was_queued(world)

    assert names_in(await search_for(world, "Books")) == ["Books"]


async def test_a_mutation_that_did_nothing_indexes_nothing(world: World) -> None:
    """There are no events for it."""
    await mutation_indexing_service(world).apply_for_mutation(MutationId.new())

    assert names_in(await search_for(world, "Books")) == []


async def test_an_entity_is_indexed_again_when_what_is_on_it_changes(
    world: World,
) -> None:
    """Its note, its tags, its contacts and its locations."""
    chore = await a_chore_named(world, "Books")
    await clear_queue(world)
    tag_ref_id, contact_ref_id, location_ref_id = await link_everything_to(
        world, EntityLink.std(NamedEntityTag.CHORE.value, chore.ref_id)
    )

    await index_what_was_queued(world)

    assert names_in(await search_for(world, "Herbert")) == ["Books"]
    assert names_in(
        await search_for(
            world,
            "Books",
            tag_ref_ids=[tag_ref_id],
            contact_ref_ids=[contact_ref_id],
            location_ref_ids=[location_ref_id],
        )
    ) == ["Books"]


async def test_the_entities_at_a_location_are_indexed_again_when_it_changes(
    world: World,
) -> None:
    """They are found by its new name."""
    books = await a_linked_chore(world, "Books")
    await index_what_was_queued(world)

    await world.execute(
        LocationUpdateUseCase,
        LocationUpdateArgs(
            ref_id=books.location_ref_id,
            name=UpdateAction.change_to(LocationName("Tower Bridge")),
            is_key=UpdateAction.do_nothing(),
            address_line=UpdateAction.do_nothing(),
            country=UpdateAction.do_nothing(),
            gps=UpdateAction.do_nothing(),
        ),
    )
    await index_what_was_queued(world)

    assert names_in(await search_for(world, "Tower Bridge")) == ["Books"]


async def test_a_person_is_indexed_again_when_their_contact_is_renamed(
    world: World,
) -> None:
    """A person is found by the name of their contact."""
    created = await world.execute(
        PersonCreateUseCase,
        PersonCreateArgs(
            name=ContactName("Frank"),
            catch_up_period=None,
            catch_up_eisen=None,
            catch_up_difficulty=None,
            catch_up_actionable_from_day=None,
            catch_up_actionable_from_month=None,
            catch_up_due_at_day=None,
            catch_up_due_at_month=None,
            schedulability=None,
            scheduling_event_duration_mins=None,
            scheduling_event_count=None,
        ),
    )
    await index_what_was_queued(world)

    await world.execute(
        ContactUpdateUseCase,
        ContactUpdateArgs(
            ref_id=created.new_contact.ref_id,
            name=UpdateAction.change_to(ContactName("Paul")),
        ),
    )
    await index_what_was_queued(world)

    page = await search_for(world, "Paul", entity_tags=[NamedEntityTag.PERSON])
    assert [match.summary.ref_id for match in page.matches] == [
        created.new_person.ref_id
    ]


async def test_an_entity_removed_is_taken_out_of_the_index(world: World) -> None:
    """It is no longer found."""
    chore = await a_chore_named(world, "Books")
    await index_what_was_queued(world)

    await world.execute(ChoreRemoveUseCase, ChoreRemoveArgs(ref_id=chore.ref_id))
    await index_what_was_queued(world)

    assert names_in(await search_for(world, "Books")) == []


async def test_who_sees_an_entity_changes_when_it_is_shared(world: World) -> None:
    """Who it is shared with finds it."""
    bob = await another_user(world)
    todo = await a_todo(world, "Buy milk")
    await index_what_was_queued(world)

    await invite(world, todo, bob)
    await index_what_was_queued(world)

    page = await search_for(world, "milk", user_ref_id=bob)
    assert [match.summary.ref_id for match in page.matches] == [todo.ref_id]


async def test_a_big_plans_milestones_are_found_by_who_it_is_shared_with(
    world: World,
) -> None:
    """They are read through the plan, so who reads it finds them."""
    bob = await another_user(world)
    big_plan = await a_big_plan(world, "Move house")
    await a_big_plan_milestone(world, big_plan.ref_id, name="Boxes packed")
    await index_what_was_queued(world)

    assert names_in(await search_for(world, "Boxes")) == ["Boxes packed"]
    assert names_in(await search_for(world, "Boxes", user_ref_id=bob)) == []

    await invite(
        world, EntityLink.std(NamedEntityTag.BIG_PLAN.value, big_plan.ref_id), bob
    )
    await index_what_was_queued(world)

    assert names_in(await search_for(world, "Boxes", user_ref_id=bob)) == [
        "Boxes packed"
    ]


async def test_a_big_plan_milestone_removed_is_taken_out_of_the_index(
    world: World,
) -> None:
    """Though it is not a crown entity, it is indexed, so it must go too."""
    big_plan = await a_big_plan(world, "Move house")
    milestone = await a_big_plan_milestone(world, big_plan.ref_id, name="Boxes packed")
    await index_what_was_queued(world)

    await world.execute(
        BigPlanMilestoneRemoveUseCase,
        BigPlanMilestoneRemoveArgs(ref_id=milestone.ref_id),
    )
    await index_what_was_queued(world)

    assert names_in(await search_for(world, "Boxes")) == []
