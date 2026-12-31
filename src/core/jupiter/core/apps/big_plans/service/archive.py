"""Shared logic for archiving a big plan."""

from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.service.unlink_dependencies import (
    BigPlanUnlinkDependenciesService,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.inbox_tasks.root import (
    InboxTask,
    InboxTaskRepository,
)
from jupiter.core.common.sub.inbox_tasks.service.archive import InboxTaskArchiveService
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.context import DomainContext
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.utils.generic_crown_archiver import generic_crown_archiver
from jupiter.framework.value import CompositeValue, value


@value
class BigPlanArchiveServiceResult(CompositeValue):
    """The result of the archive operation."""

    archived_inbox_tasks: list[InboxTask]


class BigPlanArchiveService:
    """Shared service for archiving a big plan."""

    async def do_it(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        big_plan: BigPlan,
        archival_reason: JupiterArchivalReason,
    ) -> BigPlanArchiveServiceResult:
        """Archive a big plan and all that hangs off it.

        Callers must have already authorized write access to the big plan via ACL.
        Milestones are archived as children of that big plan without a separate ACL
        check per milestone.
        """
        if big_plan.archived:
            return BigPlanArchiveServiceResult(archived_inbox_tasks=[])

        inbox_tasks_to_archive = await uow.get(
            InboxTaskRepository
        ).find_all_for_owner_created_desc(
            owner=EntityLink.std(NamedEntityTag.BIG_PLAN.value, big_plan.ref_id),
            allow_archived=True,
        )

        archived_inbox_tasks = []

        inbox_task_archive_service = InboxTaskArchiveService()
        for inbox_task in inbox_tasks_to_archive:
            if inbox_task.archived:
                continue
            await inbox_task_archive_service.do_it(
                ctx, uow, inbox_task, archival_reason
            )
            archived_inbox_tasks.append(inbox_task)

        await BigPlanUnlinkDependenciesService().unlink_dependencies(
            ctx,
            uow,
            progress_reporter,
            big_plan,
        )

        # The rest goes the generic way: the milestones and the full days
        # blocks that put them on the calendar, the plan's own time blocks, its
        # note, its tag, location and contact links and its publishing.
        await generic_crown_archiver(
            ctx, uow, progress_reporter, BigPlan, big_plan.ref_id, archival_reason
        )

        return BigPlanArchiveServiceResult(archived_inbox_tasks=archived_inbox_tasks)
