"""Builders for persons, occasions and circles, in a `World`."""

from jupiter.core.apps.prm.root import PRM
from jupiter.core.apps.prm.sub.circle.name import CircleName
from jupiter.core.apps.prm.sub.circle.root import Circle
from jupiter.core.apps.prm.sub.circle.use_case.create import (
    CircleCreateArgs,
    CircleCreateUseCase,
)
from jupiter.core.apps.prm.sub.person.root import Person
from jupiter.core.apps.prm.sub.person.sub.occasion.kind import OccasionKind
from jupiter.core.apps.prm.sub.person.sub.occasion.name import OccasionName
from jupiter.core.apps.prm.sub.person.sub.occasion.root import Occasion
from jupiter.core.apps.prm.sub.person.sub.occasion.use_case.create import (
    OccasionCreateArgs,
    OccasionCreateUseCase,
)
from jupiter.core.apps.prm.sub.person.use_case.create import (
    PersonCreateArgs,
    PersonCreateUseCase,
)
from jupiter.core.apps.prm.sub.person.use_case.regen import (
    PersonRegenArgs,
    PersonRegenUseCase,
)
from jupiter.core.apps.prm.sub.person_circle_links.root import PersonCircleLink
from jupiter.core.common.birthday import Birthday
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.inbox_tasks.root import InboxTask, InboxTaskRepository
from jupiter.core.common.sub.time_events.sub.full_days_block.root import (
    TimeEventFullDaysBlock,
    TimeEventFullDaysBlockRepository,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink


async def a_person(
    world: World,
    name: str = "Grace Hopper",
    *,
    catch_up_period: RecurringTaskPeriod | None = None,
    circles: list[Circle] | None = None,
    as_user: EntityId | None = None,
) -> Person:
    """A new person, with a catch up when given a period."""
    result = await world.execute(
        PersonCreateUseCase,
        PersonCreateArgs(
            name=ContactName(name),
            catch_up_period=catch_up_period,
            catch_up_eisen=None,
            catch_up_difficulty=None,
            catch_up_actionable_from_day=None,
            catch_up_actionable_from_month=None,
            catch_up_due_at_day=None,
            catch_up_due_at_month=None,
            schedulability=None,
            scheduling_event_duration_mins=None,
            scheduling_event_count=None,
            circle_ref_ids=[circle.ref_id for circle in circles or []],
        ),
        as_user=as_user,
    )
    return result.new_person


async def a_circle(
    world: World, name: str = "Friends", *, as_user: EntityId | None = None
) -> Circle:
    """A new circle."""
    result = await world.execute(
        CircleCreateUseCase, CircleCreateArgs(name=CircleName(name)), as_user=as_user
    )
    return result.new_circle


async def an_occasion(
    world: World,
    person: Person,
    name: str = "Birthday",
    *,
    kind: OccasionKind = OccasionKind.BIRTHDAY,
    day: int = 9,
    month: int = 12,
    as_user: EntityId | None = None,
) -> Occasion:
    """A new occasion of a person, on the 9th of December by default."""
    result = await world.execute(
        OccasionCreateUseCase,
        OccasionCreateArgs(
            person_ref_id=person.ref_id,
            kind=kind,
            name=OccasionName(name),
            date=Birthday.build(day, month),
            schedulability=None,
            scheduling_event_duration_mins=None,
            scheduling_event_count=None,
        ),
        as_user=as_user,
    )
    return result.new_occasion


async def regen(
    world: World, person: Person, *, as_user: EntityId | None = None
) -> None:
    """Make the tasks and time blocks of a person and their occasions."""
    await world.execute(
        PersonRegenUseCase, PersonRegenArgs(ref_id=person.ref_id), as_user=as_user
    )


def person_link(person: Person) -> EntityLink:
    """The link to a person, what hangs off them is owned by."""
    return EntityLink.std(NamedEntityTag.PERSON.value, person.ref_id)


def occasion_link(occasion: Occasion) -> EntityLink:
    """The link to an occasion, what hangs off it is owned by."""
    return EntityLink.std(NamedEntityTag.OCCASION.value, occasion.ref_id)


def circle_link(circle: Circle) -> EntityLink:
    """The link to a circle, the way it is shared."""
    return EntityLink.std(NamedEntityTag.CIRCLE.value, circle.ref_id)


async def the_prm(world: World, workspace_ref_id: EntityId | None = None) -> PRM:
    """The PRM of a workspace, the world's by default."""
    async with world.uow() as uow:
        return await uow.get_for(PRM).load_by_parent(
            workspace_ref_id or world.workspace_ref_id
        )


async def load_person(world: World, person: Person) -> Person | None:
    """A person as stored now, archived too, or none when removed."""
    async with world.uow() as uow:
        return await uow.get_for(Person).load_optional_by_id(
            person.ref_id, allow_archived=True
        )


async def load_occasion(world: World, occasion: Occasion) -> Occasion | None:
    """An occasion as stored now, archived too, or none when removed."""
    async with world.uow() as uow:
        return await uow.get_for(Occasion).load_optional_by_id(
            occasion.ref_id, allow_archived=True
        )


async def circles_of(world: World, person: Person) -> set[EntityId]:
    """The circles a person is in, by their links in the person's PRM."""
    async with world.uow() as uow:
        links = await uow.get_for_record(PersonCircleLink).find_all(
            person.parent_ref_id
        )
    return {link.circle_ref_id for link in links if link.person_ref_id == person.ref_id}


async def tasks_of(world: World, link: EntityLink) -> list[InboxTask]:
    """The inbox tasks owned by a person or an occasion, archived too."""
    async with world.uow() as uow:
        return await uow.get(InboxTaskRepository).find_all_for_owner_created_desc(
            owner=link, allow_archived=True
        )


async def blocks_of(world: World, occasion: Occasion) -> list[TimeEventFullDaysBlock]:
    """The time blocks of an occasion, archived too."""
    async with world.uow() as uow:
        return await uow.get(TimeEventFullDaysBlockRepository).find_for_owner(
            occasion_link(occasion), allow_archived=True
        )
