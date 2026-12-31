"""An occasion."""

import abc
import dataclasses

from jupiter.core.apps.prm.sub.person.sub.occasion.kind import OccasionKind
from jupiter.core.apps.prm.sub.person.sub.occasion.name import OccasionName
from jupiter.core.apps.prm.sub.person.sub.occasion.synced_state import (
    OccasionSyncedState,
)
from jupiter.core.common.birthday import Birthday
from jupiter.core.common.scheduling_params import SchedulingParams
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.tags.sub.link.root import TagLink
from jupiter.core.common.sub.time_events.sub.full_days_block.root import (
    TimeEventFullDaysBlock,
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
from jupiter.framework.storage.repository import LeafEntityRepository
from jupiter.framework.update_action import UpdateAction


@entity("Person")
class Occasion(LeafEntity):
    """An occasion."""

    person: ParentLink
    kind: OccasionKind
    name: OccasionName
    date: Birthday
    scheduling_params: SchedulingParams
    synced: OccasionSyncedState
    sync_pending_since: Timestamp | None

    tag_link = OwnsAtMostOne(
        TagLink, owner=IsEntityLinkStd(NamedEntityTag.OCCASION.value)
    )
    note = OwnsAtMostOne(Note, owner=IsEntityLinkStd(NamedEntityTag.OCCASION.value))

    birthday_time_event_blocks = OwnsMany(
        TimeEventFullDaysBlock,
        owner=IsEntityLinkStd(NamedEntityTag.OCCASION.value),
    )
    birthday_inbox_tasks = OwnsMany(
        InboxTask,
        owner=IsEntityLinkStd(NamedEntityTag.OCCASION.value),
    )

    @staticmethod
    @create_entity_action
    def new_occasion(
        ctx: DomainContext,
        person_ref_id: EntityId,
        kind: OccasionKind,
        name: OccasionName,
        date: Birthday,
        scheduling_params: SchedulingParams,
    ) -> "Occasion":
        """Create an occasion."""
        return Occasion._create(
            ctx,
            person=ParentLink(person_ref_id),
            kind=kind,
            name=name,
            date=date,
            scheduling_params=scheduling_params,
            # Creating it generates its first tasks from these values.
            synced=OccasionSyncedState(
                name=name, kind=kind, date=date, synced_time=ctx.action_timestamp
            ),
            sync_pending_since=None,
        )

    @update_entity_action
    def update(
        self,
        ctx: DomainContext,
        kind: UpdateAction[OccasionKind],
        name: UpdateAction[OccasionName],
        date: UpdateAction[Birthday],
        scheduling_params: UpdateAction[SchedulingParams],
    ) -> "Occasion":
        """Update the occasion."""
        new_kind = kind.or_else(self.kind)
        new_name = name.or_else(self.name)
        new_date = date.or_else(self.date)
        # Only the occasion changes: its tasks catch up when it is synced. Until
        # then it is pending, from the first change that moved it away from
        # what they were made from, and it stops being once it is back there.
        in_sync = self.synced.same_values_as(
            OccasionSyncedState(
                name=new_name,
                kind=new_kind,
                date=new_date,
                synced_time=self.synced.synced_time,
            )
        )
        return self._new_version(
            ctx,
            kind=new_kind,
            name=new_name,
            date=new_date,
            scheduling_params=scheduling_params.or_else(self.scheduling_params),
            sync_pending_since=(
                None if in_sync else (self.sync_pending_since or ctx.action_timestamp)
            ),
        )

    def sync_values(self) -> OccasionSyncedState:
        """What its tasks would be made from now, taken at the last sync's time."""
        return OccasionSyncedState(
            name=self.name,
            kind=self.kind,
            date=self.date,
            synced_time=self.synced.synced_time,
        )

    @property
    def is_sync_pending(self) -> bool:
        """Whether it changed in a way its tasks have not caught up with."""
        return self.sync_pending_since is not None

    @update_entity_action
    def mark_synced(self, ctx: DomainContext) -> "Occasion":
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

    def date_in_year(self, a_date: ADate) -> ADate:
        """Get the date of the occasion in the given year."""
        return self.date.birthday_in_year(a_date)


class OccasionRepository(LeafEntityRepository[Occasion], abc.ABC):
    """The repository for occasions."""
