"""Remove an occasion."""

from jupiter.core.apps.prm.sub.person.sub.occasion.root import Occasion
from jupiter.core.common.sub.inbox_tasks.root import InboxTaskRepository
from jupiter.core.common.sub.inbox_tasks.service.remove import InboxTaskRemoveService
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.context import DomainContext
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.utils.generic_crown_remover import generic_crown_remover


class OccasionRemoveService:
    """Remove an occasion and all that hangs off it."""

    async def do_it(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        ref_id: EntityId,
    ) -> None:
        """Remove the occasion.

        Callers must have already authorized write access to its person via ACL.
        Its inbox tasks go through the inbox task remover, which also drops the
        time plan activities that point at them; its time blocks, note and tags
        go with it the generic way.
        """
        inbox_tasks = await uow.get(
            InboxTaskRepository
        ).find_all_for_owner_created_desc(
            owner=EntityLink.std(NamedEntityTag.OCCASION.value, ref_id),
            allow_archived=True,
        )
        for inbox_task in inbox_tasks:
            await InboxTaskRemoveService().do_it(
                ctx, uow, progress_reporter, inbox_task
            )

        await generic_crown_remover(ctx, uow, progress_reporter, Occasion, ref_id)
