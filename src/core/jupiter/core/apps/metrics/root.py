"""A metric."""

import dataclasses

from jupiter.core.apps.metrics.direction import MetricDirection
from jupiter.core.apps.metrics.name import MetricName
from jupiter.core.apps.metrics.sub.entry.root import MetricEntry
from jupiter.core.apps.metrics.synced_state import MetricSyncedState
from jupiter.core.apps.metrics.unit import MetricUnit
from jupiter.core.common.entity_icon import EntityIcon
from jupiter.core.common.recurring_task_gen_params import RecurringTaskGenParams
from jupiter.core.common.scheduling_params import SchedulingParams
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.notes.root import Note
from jupiter.core.common.sub.publish.sub.entity.root import PublishEntity
from jupiter.core.common.sub.tags.sub.link.root import TagLink
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    BranchEntity,
    ContainsMany,
    IsEntityLinkStd,
    IsRefId,
    OwnsAtMostOne,
    OwnsMany,
    ParentLink,
    create_entity_action,
    entity,
    update_entity_action,
)
from jupiter.framework.update_action import UpdateAction


@entity("MetricCollection")
class Metric(BranchEntity):
    """A metric."""

    metric_collection: ParentLink
    name: MetricName
    is_key: bool
    icon: EntityIcon | None
    collection_params: RecurringTaskGenParams | None
    scheduling_params: SchedulingParams
    metric_unit: MetricUnit | None
    metric_direction: MetricDirection
    synced: MetricSyncedState
    sync_pending_since: Timestamp | None

    entries = ContainsMany(MetricEntry, metric_ref_id=IsRefId())
    collection_tasks = OwnsMany(
        InboxTask,
        owner=IsEntityLinkStd(NamedEntityTag.METRIC.value),
    )
    tag_link = OwnsAtMostOne(
        TagLink, owner=IsEntityLinkStd(NamedEntityTag.METRIC.value)
    )
    note = OwnsAtMostOne(Note, owner=IsEntityLinkStd(NamedEntityTag.METRIC.value))
    publish_entity = OwnsAtMostOne(
        PublishEntity, owner=IsEntityLinkStd(NamedEntityTag.METRIC.value)
    )

    @staticmethod
    @create_entity_action
    def new_metric(
        ctx: DomainContext,
        metric_collection_ref_id: EntityId,
        name: MetricName,
        is_key: bool,
        icon: EntityIcon | None,
        collection_params: RecurringTaskGenParams | None,
        scheduling_params: SchedulingParams,
        metric_unit: MetricUnit | None,
        metric_direction: MetricDirection,
    ) -> "Metric":
        """Create a metric."""
        return Metric._create(
            ctx,
            metric_collection=ParentLink(metric_collection_ref_id),
            name=name,
            is_key=is_key,
            icon=icon,
            collection_params=collection_params,
            scheduling_params=scheduling_params,
            metric_unit=metric_unit,
            metric_direction=metric_direction,
            # Creating it generates its first task from these values.
            synced=MetricSyncedState(
                name=name,
                collection_params=collection_params,
                synced_time=ctx.action_timestamp,
            ),
            sync_pending_since=None,
        )

    @update_entity_action
    def update(
        self,
        ctx: DomainContext,
        name: UpdateAction[MetricName],
        is_key: UpdateAction[bool],
        icon: UpdateAction[EntityIcon | None],
        collection_params: UpdateAction[RecurringTaskGenParams | None],
        scheduling_params: UpdateAction[SchedulingParams],
        metric_direction: UpdateAction[MetricDirection],
    ) -> "Metric":
        """Change the metric."""
        new_name = name.or_else(self.name)
        new_collection_params = collection_params.or_else(self.collection_params)
        # Only the metric changes: its tasks catch up when it is synced. Until
        # then it is pending, from the first change that moved it away from
        # what they were made from, and it stops being once it is back there.
        in_sync = self.synced.same_values_as(
            MetricSyncedState(
                name=new_name,
                collection_params=new_collection_params,
                synced_time=self.synced.synced_time,
            )
        )
        return self._new_version(
            ctx,
            name=new_name,
            is_key=is_key.or_else(self.is_key),
            icon=icon.or_else(self.icon),
            collection_params=new_collection_params,
            scheduling_params=scheduling_params.or_else(self.scheduling_params),
            metric_direction=metric_direction.or_else(self.metric_direction),
            sync_pending_since=(
                None if in_sync else (self.sync_pending_since or ctx.action_timestamp)
            ),
        )

    def sync_values(self) -> MetricSyncedState:
        """What its tasks would be made from now, taken at the last sync's time."""
        return MetricSyncedState(
            name=self.name,
            collection_params=self.collection_params,
            synced_time=self.synced.synced_time,
        )

    @property
    def is_sync_pending(self) -> bool:
        """Whether it changed in a way its tasks have not caught up with."""
        return self.sync_pending_since is not None

    @update_entity_action
    def mark_synced(self, ctx: DomainContext) -> "Metric":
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
