"""Shared service for removing a metric."""

from jupiter.core.apps.metrics.root import Metric
from jupiter.core.apps.metrics.sub.entry.root import MetricEntry
from jupiter.core.common.sub.inbox_tasks.root import InboxTaskRepository
from jupiter.core.common.sub.inbox_tasks.service.remove import InboxTaskRemoveService
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.context import DomainContext
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.utils.generic_crown_remover import generic_crown_remover


class MetricRemoveService:
    """Shared service for removing a metric."""

    async def execute(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        metric: Metric,
    ) -> None:
        """Remove a metric, its entries, and all that hangs off either.

        Collection tasks go through the inbox task remover, which also drops
        the time plan activities that point at them. The generic remover
        follows what an entity owns, not what it contains, so the entries,
        which the metric contains, go one by one before the metric.
        """
        collection_tasks = await uow.get(
            InboxTaskRepository
        ).find_all_for_owner_created_desc(
            allow_archived=True,
            owner=EntityLink.std(NamedEntityTag.METRIC.value, metric.ref_id),
        )
        for inbox_task in collection_tasks:
            await InboxTaskRemoveService().do_it(
                ctx, uow, progress_reporter, inbox_task
            )

        entries = await uow.get_for(MetricEntry).find_all(
            metric.ref_id, allow_archived=True
        )
        for entry in entries:
            await generic_crown_remover(
                ctx, uow, progress_reporter, MetricEntry, entry.ref_id
            )

        await generic_crown_remover(ctx, uow, progress_reporter, Metric, metric.ref_id)
