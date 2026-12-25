"""Shared service for removing a smart list."""

from jupiter.core.apps.smart_lists.root import SmartList
from jupiter.core.apps.smart_lists.sub.item.root import SmartListItem
from jupiter.framework.context import DomainContext
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.utils.generic_crown_remover import generic_crown_remover


class SmartListRemoveService:
    """Shared service for removing a smart list."""

    async def execute(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        smart_list: SmartList,
    ) -> None:
        """Remove a smart list, its items, and all that hangs off either.

        The generic remover follows what an entity owns, not what it contains,
        so the items, which the list contains, go one by one first.
        """
        items = await uow.get_for(SmartListItem).find_all(
            smart_list.ref_id, allow_archived=True
        )
        for item in items:
            await generic_crown_remover(
                ctx, uow, progress_reporter, SmartListItem, item.ref_id
            )
        await generic_crown_remover(
            ctx, uow, progress_reporter, SmartList, smart_list.ref_id
        )
