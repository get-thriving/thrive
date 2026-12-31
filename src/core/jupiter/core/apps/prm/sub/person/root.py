"""A person."""

import dataclasses

from jupiter.core.apps.prm.sub.person.sub.occasion.root import Occasion
from jupiter.core.apps.prm.sub.person.synced_state import PersonSyncedState
from jupiter.core.common.recurring_task_gen_params import RecurringTaskGenParams
from jupiter.core.common.scheduling_params import SchedulingParams
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.common.sub.contacts.sub.link.root import ContactLink
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.locations.sub.link.root import LocationLink
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.publish.sub.entity.root import PublishEntity
from jupiter.core.common.sub.tags.sub.link.root import TagLink
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    ContainsMany,
    IsEntityLinkStd,
    IsRefId,
    LeafEntity,
    OwnsAtMostOne,
    OwnsMany,
    OwnsOne,
    ParentLink,
    create_entity_action,
    entity,
    update_entity_action,
)
from jupiter.framework.update_action import UpdateAction


@entity("PRM")
class Person(LeafEntity):
    """A person."""

    prm: ParentLink
    catch_up_params: RecurringTaskGenParams | None
    scheduling_params: SchedulingParams
    synced: PersonSyncedState
    sync_pending_since: Timestamp | None

    occasions = ContainsMany(Occasion, person_ref_id=IsRefId())

    catch_up_tasks = OwnsMany(
        InboxTask,
        owner=IsEntityLinkStd(NamedEntityTag.PERSON.value),
    )
    tag_link = OwnsAtMostOne(
        TagLink, owner=IsEntityLinkStd(NamedEntityTag.PERSON.value)
    )
    location_link = OwnsAtMostOne(
        LocationLink, owner=IsEntityLinkStd(NamedEntityTag.PERSON.value)
    )
    contact_link = OwnsOne(
        ContactLink,
        owner=IsEntityLinkStd(NamedEntityTag.PERSON.value),
    )
    note = OwnsAtMostOne(Note, owner=IsEntityLinkStd(NamedEntityTag.PERSON.value))
    publish_entity = OwnsAtMostOne(
        PublishEntity, owner=IsEntityLinkStd(NamedEntityTag.PERSON.value)
    )

    @staticmethod
    @create_entity_action
    def new_person(
        ctx: DomainContext,
        prm_ref_id: EntityId,
        contact_name: ContactName,
        catch_up_params: RecurringTaskGenParams | None,
        scheduling_params: SchedulingParams,
    ) -> "Person":
        """Create a person, named by its contact."""
        return Person._create(
            ctx,
            prm=ParentLink(prm_ref_id),
            name=EntityName("A Person"),
            catch_up_params=catch_up_params,
            scheduling_params=scheduling_params,
            # Creating it generates its first tasks from these values.
            synced=PersonSyncedState(
                name=contact_name,
                catch_up_params=catch_up_params,
                synced_time=ctx.action_timestamp,
            ),
            sync_pending_since=None,
        )

    @update_entity_action
    def update(
        self,
        ctx: DomainContext,
        contact_name: ContactName,
        catch_up_params: UpdateAction[RecurringTaskGenParams | None],
        scheduling_params: UpdateAction[SchedulingParams],
    ) -> "Person":
        """Update the person, whose contact is now named `contact_name`."""
        new_catch_up_params = catch_up_params.or_else(self.catch_up_params)
        # Only the person changes: its tasks catch up when it is synced. Until
        # then it is pending, from the first change that moved it away from
        # what they were made from, and it stops being once it is back there.
        in_sync = self.synced.same_values_as(
            PersonSyncedState(
                name=contact_name,
                catch_up_params=new_catch_up_params,
                synced_time=self.synced.synced_time,
            )
        )
        return self._new_version(
            ctx,
            catch_up_params=new_catch_up_params,
            scheduling_params=scheduling_params.or_else(self.scheduling_params),
            sync_pending_since=(
                None if in_sync else (self.sync_pending_since or ctx.action_timestamp)
            ),
        )

    def sync_values(self, contact_name: ContactName) -> PersonSyncedState:
        """What its tasks would be made from now, taken at the last sync's time."""
        return PersonSyncedState(
            name=contact_name,
            catch_up_params=self.catch_up_params,
            synced_time=self.synced.synced_time,
        )

    @property
    def is_sync_pending(self) -> bool:
        """Whether it changed in a way its tasks have not caught up with."""
        return self.sync_pending_since is not None

    @update_entity_action
    def mark_synced(self, ctx: DomainContext, contact_name: ContactName) -> "Person":
        """Note that its tasks were just generated from what it is now."""
        values = self.sync_values(contact_name)
        if not self.is_sync_pending and self.synced.same_values_as(values):
            return self
        return self._new_version(
            ctx,
            synced=dataclasses.replace(values, synced_time=ctx.action_timestamp),
            sync_pending_since=None,
        )

    @property
    def preparation_days_cnt_for_birthday(self) -> int:
        """How many days in advance to prepare for the birthday of this person."""
        # TODO: derive this from circle membership (e.g. Family/Friend) once we
        # have a robust way to query memberships here.
        return 2
