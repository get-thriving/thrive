"""A chore."""

import dataclasses

from jupiter.core.apps.chores.name import ChoreName
from jupiter.core.apps.chores.synced_state import ChoreSyncedState
from jupiter.core.common.recurring_task_gen_params import RecurringTaskGenParams
from jupiter.core.common.scheduling_params import SchedulingParams
from jupiter.core.common.sub.contacts.sub.link.root import ContactLink
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.locations.sub.link.root import LocationLink
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.publish.sub.entity.root import PublishEntity
from jupiter.core.common.sub.tags.sub.link.root import TagLink
from jupiter.core.common.sub.time_events.sub.in_day_block.root import (
    TimeEventInDayBlock,
)
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    IsEntityLinkStd,
    LeafEntity,
    OwnsAtMostOne,
    OwnsMany,
    ParentLink,
    create_entity_action,
    entity,
    update_entity_action,
)
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction


@entity("ChoreCollection")
class Chore(LeafEntity):
    """A chore."""

    chore_collection: ParentLink
    aspect_ref_id: EntityId
    chapter_ref_id: EntityId | None
    goal_ref_id: EntityId | None
    stack_ref_id: EntityId | None
    name: ChoreName
    is_key: bool
    gen_params: RecurringTaskGenParams
    scheduling_params: SchedulingParams
    suspended: bool
    must_do: bool
    start_at_date: ADate
    end_at_date: ADate | None
    # What its inbox tasks were last generated from, and since when it has
    # moved away from that, if it has (ADR 0029).
    synced: ChoreSyncedState
    sync_pending_since: Timestamp | None

    inbox_tasks = OwnsMany(
        InboxTask,
        owner=IsEntityLinkStd(NamedEntityTag.CHORE.value),
    )
    time_event_in_day_blocks = OwnsMany(
        TimeEventInDayBlock,
        owner=IsEntityLinkStd(NamedEntityTag.CHORE.value),
    )
    tag_link = OwnsAtMostOne(TagLink, owner=IsEntityLinkStd(NamedEntityTag.CHORE.value))
    contact_link = OwnsAtMostOne(
        ContactLink, owner=IsEntityLinkStd(NamedEntityTag.CHORE.value)
    )
    location_link = OwnsAtMostOne(
        LocationLink, owner=IsEntityLinkStd(NamedEntityTag.CHORE.value)
    )
    note = OwnsAtMostOne(Note, owner=IsEntityLinkStd(NamedEntityTag.CHORE.value))
    publish_entity = OwnsAtMostOne(
        PublishEntity, owner=IsEntityLinkStd(NamedEntityTag.CHORE.value)
    )

    @staticmethod
    @create_entity_action
    def new_chore(
        ctx: DomainContext,
        today: ADate,
        chore_collection_ref_id: EntityId,
        aspect_ref_id: EntityId,
        chapter_ref_id: EntityId | None,
        goal_ref_id: EntityId | None,
        stack_ref_id: EntityId | None,
        name: ChoreName,
        is_key: bool,
        gen_params: RecurringTaskGenParams,
        scheduling_params: SchedulingParams,
        start_at_date: ADate | None,
        end_at_date: ADate | None,
        suspended: bool,
        must_do: bool,
    ) -> "Chore":
        """Create a chore, which starts today unless told otherwise.

        Today is the user's, which the time of the action does not say.
        """
        if (
            start_at_date is not None
            and end_at_date is not None
            and start_at_date >= end_at_date
        ):
            raise InputValidationError(
                f"Start date {start_at_date} is after {end_at_date}",
            )
        if start_at_date is None and end_at_date is not None and end_at_date < today:
            raise InputValidationError(f"End date {end_at_date} is before {today}")

        return Chore._create(
            ctx,
            chore_collection=ParentLink(chore_collection_ref_id),
            aspect_ref_id=aspect_ref_id,
            chapter_ref_id=chapter_ref_id,
            goal_ref_id=goal_ref_id,
            stack_ref_id=stack_ref_id,
            name=name,
            is_key=is_key,
            gen_params=gen_params,
            scheduling_params=scheduling_params,
            suspended=suspended,
            must_do=must_do,
            start_at_date=start_at_date if start_at_date else today,
            end_at_date=end_at_date,
            # Creating it generates its first task from these values.
            synced=ChoreSyncedState(
                name=name,
                is_key=is_key,
                gen_params=gen_params,
                synced_time=ctx.action_timestamp,
            ),
            sync_pending_since=None,
        )

    @update_entity_action
    def update(
        self,
        ctx: DomainContext,
        name: UpdateAction[ChoreName],
        aspect_ref_id: UpdateAction[EntityId],
        chapter_ref_id: UpdateAction[EntityId | None],
        goal_ref_id: UpdateAction[EntityId | None],
        stack_ref_id: UpdateAction[EntityId | None],
        is_key: UpdateAction[bool],
        gen_params: UpdateAction[RecurringTaskGenParams],
        scheduling_params: UpdateAction[SchedulingParams],
        must_do: UpdateAction[bool],
        start_at_date: UpdateAction[ADate],
        end_at_date: UpdateAction[ADate | None],
        suspended: UpdateAction[bool],
    ) -> "Chore":
        """Update the chore."""
        if gen_params.should_change:
            the_gen_params = gen_params.just_the_value
            if the_gen_params.period != self.gen_params.period:
                raise InputValidationError(
                    "Chore period cannot be changed, create a new chore instead"
                )
        else:
            the_gen_params = self.gen_params

        if start_at_date.should_change or end_at_date.should_change:
            the_start_at_date = start_at_date.or_else(self.start_at_date)
            the_end_at_date = end_at_date.or_else(self.end_at_date)
            if the_end_at_date is not None and the_start_at_date >= the_end_at_date:
                raise InputValidationError(
                    f"Start date {the_start_at_date} is after end date {the_end_at_date}",
                )
        else:
            the_start_at_date = self.start_at_date
            the_end_at_date = self.end_at_date

        new_name = name.or_else(self.name)
        new_is_key = is_key.or_else(self.is_key)
        # Only the chore changes: its tasks catch up when it is synced. Until
        # then it is pending, from the first change that moved it away from
        # what they were made from, and it stops being once it is back there.
        in_sync = self.synced.same_values_as(
            ChoreSyncedState(
                name=new_name,
                is_key=new_is_key,
                gen_params=the_gen_params,
                synced_time=self.synced.synced_time,
            )
        )

        return self._new_version(
            ctx,
            name=new_name,
            aspect_ref_id=aspect_ref_id.or_else(self.aspect_ref_id),
            chapter_ref_id=chapter_ref_id.or_else(self.chapter_ref_id),
            goal_ref_id=goal_ref_id.or_else(self.goal_ref_id),
            stack_ref_id=stack_ref_id.or_else(self.stack_ref_id),
            is_key=new_is_key,
            gen_params=the_gen_params,
            scheduling_params=scheduling_params.or_else(self.scheduling_params),
            must_do=must_do.or_else(self.must_do),
            start_at_date=the_start_at_date,
            end_at_date=the_end_at_date,
            suspended=suspended.or_else(self.suspended),
            sync_pending_since=(
                None if in_sync else (self.sync_pending_since or ctx.action_timestamp)
            ),
        )

    def sync_values(self) -> ChoreSyncedState:
        """What its tasks would be made from now, taken at the last sync's time."""
        return ChoreSyncedState(
            name=self.name,
            is_key=self.is_key,
            gen_params=self.gen_params,
            synced_time=self.synced.synced_time,
        )

    @property
    def is_sync_pending(self) -> bool:
        """Whether it changed in a way its tasks have not caught up with."""
        return self.sync_pending_since is not None

    @update_entity_action
    def mark_synced(self, ctx: DomainContext) -> "Chore":
        """Note that its tasks were just generated from what it is now."""
        if not self.is_sync_pending and self.synced.same_values_as(self.sync_values()):
            return self
        return self._new_version(
            ctx,
            synced=dataclasses.replace(
                self.sync_values(), synced_time=ctx.action_timestamp
            ),
            sync_pending_since=None,
        )

    @update_entity_action
    def change_stack(
        self, ctx: DomainContext, stack_ref_id: EntityId | None
    ) -> "Chore":
        """Assign or clear the chore stack."""
        if self.stack_ref_id == stack_ref_id:
            return self
        return self._new_version(
            ctx,
            stack_ref_id=stack_ref_id,
        )

    @update_entity_action
    def suspend(self, ctx: DomainContext) -> "Chore":
        """Suspend the chore."""
        if self.suspended:
            return self
        return self._new_version(
            ctx,
            suspended=True,
        )

    @update_entity_action
    def unsuspend(self, ctx: DomainContext) -> "Chore":
        """Unsuspend the chore."""
        if not self.suspended:
            return self
        return self._new_version(
            ctx,
            suspended=False,
        )

    def is_in_active_interval(self, start_date: ADate, end_date: ADate) -> bool:
        """Checks whether a particular date range is in this active interval."""
        chore_start_date = self.start_at_date
        chore_end_date = self.end_at_date if self.end_at_date else None

        if chore_end_date is None:
            # Just a start date interval, so at least the end date should be in it
            return end_date >= chore_start_date
        else:
            # Both a start date and an end date are present. At least one of the start date or end date of
            # the interval we're comparing against should be in this interval.
            return (
                chore_start_date <= start_date <= chore_end_date
                or chore_start_date <= end_date <= chore_end_date
            )

    def would_generate_in_time_plan(
        self, time_plan_start_date: ADate, time_plan_end_date: ADate
    ) -> bool:
        """Whether gen would create a chore task overlapping a time plan."""
        if self.suspended:
            return False
        return self.gen_params.would_generate_in_time_plan(
            time_plan_start_date,
            time_plan_end_date,
            self.name,
            schedule_keep_predicate=lambda schedule: self.is_in_active_interval(
                schedule.first_day, schedule.end_day
            ),
        )
