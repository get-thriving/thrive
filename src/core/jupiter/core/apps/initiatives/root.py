"""An initiative."""

from jupiter.core.apps.initiatives.initiative_date import InitiativeDate
from jupiter.core.apps.initiatives.name import InitiativeName
from jupiter.core.apps.initiatives.status import InitiativeStatus
from jupiter.core.apps.initiatives.sub.measure.root import InitiativeMeasure
from jupiter.core.common.sub.contacts.sub.link.root import ContactLink
from jupiter.core.common.sub.locations.sub.link.root import LocationLink
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.tags.sub.link.root import TagLink
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    ContainsMany,
    IsEntityLinkStd,
    IsRefId,
    LeafEntity,
    OwnsAtMostOne,
    ParentLink,
    create_entity_action,
    entity,
    update_entity_action,
)
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction


@entity("InitiativeCollection")
class Initiative(LeafEntity):
    """A plan bigger than a big plan, and more concrete than a goal of the life plan."""

    initiative_collection: ParentLink
    aspect_ref_id: EntityId
    chapter_ref_id: EntityId | None
    goal_ref_id: EntityId | None
    name: InitiativeName
    status: InitiativeStatus
    is_key: bool
    start_date: InitiativeDate
    end_date: InitiativeDate
    working_time: Timestamp | None
    completed_time: Timestamp | None

    measures = ContainsMany(InitiativeMeasure, initiative_ref_id=IsRefId())
    tag_link = OwnsAtMostOne(
        TagLink, owner=IsEntityLinkStd(NamedEntityTag.INITIATIVE.value)
    )
    location_link = OwnsAtMostOne(
        LocationLink, owner=IsEntityLinkStd(NamedEntityTag.INITIATIVE.value)
    )
    contact_link = OwnsAtMostOne(
        ContactLink, owner=IsEntityLinkStd(NamedEntityTag.INITIATIVE.value)
    )
    note = OwnsAtMostOne(Note, owner=IsEntityLinkStd(NamedEntityTag.INITIATIVE.value))

    @staticmethod
    @create_entity_action
    def new_initiative(
        ctx: DomainContext,
        initiative_collection_ref_id: EntityId,
        aspect_ref_id: EntityId,
        chapter_ref_id: EntityId | None,
        goal_ref_id: EntityId | None,
        name: InitiativeName,
        is_key: bool,
        start_date: InitiativeDate,
        end_date: InitiativeDate,
    ) -> "Initiative":
        """Create an initiative, which is not started."""
        Initiative._check_start_and_end_dates(start_date, end_date)

        return Initiative._create(
            ctx,
            initiative_collection=ParentLink(initiative_collection_ref_id),
            aspect_ref_id=aspect_ref_id,
            chapter_ref_id=chapter_ref_id,
            goal_ref_id=goal_ref_id,
            name=name,
            status=InitiativeStatus.NOT_STARTED,
            is_key=is_key,
            start_date=start_date,
            end_date=end_date,
            working_time=None,
            completed_time=None,
        )

    @update_entity_action
    def update(
        self,
        ctx: DomainContext,
        name: UpdateAction[InitiativeName],
        status: UpdateAction[InitiativeStatus],
        aspect_ref_id: UpdateAction[EntityId],
        chapter_ref_id: UpdateAction[EntityId | None],
        goal_ref_id: UpdateAction[EntityId | None],
        is_key: UpdateAction[bool],
        start_date: UpdateAction[InitiativeDate],
        end_date: UpdateAction[InitiativeDate],
    ) -> "Initiative":
        """Update the initiative."""
        new_status = status.or_else(self.status)
        new_start_date = start_date.or_else(self.start_date)
        new_end_date = end_date.or_else(self.end_date)
        Initiative._check_start_and_end_dates(new_start_date, new_end_date)

        return self._new_version(
            ctx,
            name=name.or_else(self.name),
            status=new_status,
            aspect_ref_id=aspect_ref_id.or_else(self.aspect_ref_id),
            chapter_ref_id=chapter_ref_id.or_else(self.chapter_ref_id),
            goal_ref_id=goal_ref_id.or_else(self.goal_ref_id),
            is_key=is_key.or_else(self.is_key),
            start_date=new_start_date,
            end_date=new_end_date,
            working_time=(
                (self.working_time or ctx.action_timestamp)
                if new_status.is_started
                else None
            ),
            completed_time=(
                (self.completed_time or ctx.action_timestamp)
                if new_status.is_finished
                else None
            ),
        )

    @staticmethod
    def _check_start_and_end_dates(
        start_date: InitiativeDate, end_date: InitiativeDate
    ) -> None:
        # Days are compared, as a quarter can start before a month that is in it.
        if end_date.last_day < start_date.first_day:
            raise InputValidationError(
                f"The end {end_date} should not be before the start {start_date}"
            )
