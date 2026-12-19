"""Tests for finding the shared entities that own an entity by a link of theirs."""

from jupiter.core.apps.metrics.sub.entry.root import MetricEntry
from jupiter.core.apps.schedule.sub.event_in_day.root import ScheduleEventInDay
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.common.sub.access.sub.grant.service.find_shareable_owns_parents import (
    FindShareableOwnsParentsService,
)
from jupiter.core.common.sub.access.testing.builders import a_todo
from jupiter.core.common.sub.time_events.testing.builders import (
    a_schedule_stream,
    an_event_in_day,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World, concept_registry
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.concepts.registry import ConceptNotFoundError
from jupiter.framework.entity import Entity


async def test_an_event_is_owned_by_its_stream(world: World) -> None:
    """Though its parent is the schedule domain."""
    stream_ref_id = await a_schedule_stream(world)
    event = (await an_event_in_day(world, stream_ref_id)).new_schedule_event_in_day

    parents = FindShareableOwnsParentsService(concept_registry()).find_for_entity(event)

    assert parents == [
        EntityLink.std(NamedEntityTag.SCHEDULE_STREAM.value, stream_ref_id)
    ]


def test_an_entry_is_found_through_its_parent_instead() -> None:
    """A metric contains its entries by their parent link."""
    entry = MetricEntry.new_metric_entry(
        make_domain_context(), EntityId("3"), ADate.from_str("2026-06-15"), 1.0
    )

    assert (
        FindShareableOwnsParentsService(concept_registry()).find_for_entity(entry) == []
    )


async def test_a_todo_has_no_such_owner(world: World) -> None:
    """Nothing shared owns it."""
    todo = await a_todo(world)
    async with world.uow() as uow:
        loaded = await uow.get_for(TodoTask).load_by_id(todo.ref_id)

    assert (
        FindShareableOwnsParentsService(concept_registry()).find_for_entity(loaded)
        == []
    )


class _KnowsNothing:
    def get_entity_by_name(self, name: str) -> type[Entity]:
        raise ConceptNotFoundError(name)


async def test_types_that_are_not_known_are_skipped(world: World) -> None:
    """As if they owned nothing."""
    stream_ref_id = await a_schedule_stream(world)
    event: ScheduleEventInDay = (
        await an_event_in_day(world, stream_ref_id)
    ).new_schedule_event_in_day

    service = FindShareableOwnsParentsService(_KnowsNothing())  # type: ignore[arg-type]

    assert service.find_for_entity(event) == []
