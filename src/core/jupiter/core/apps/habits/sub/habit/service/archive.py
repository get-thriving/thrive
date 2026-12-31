"""Shared service for archiving a habit."""

from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.inbox_tasks.root import InboxTaskRepository
from jupiter.core.common.sub.inbox_tasks.service.archive import InboxTaskArchiveService
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.context import DomainContext
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.utils.generic_crown_archiver import generic_crown_archiver


class HabitArchiveService:
    """Shared service for archiving a habit."""

    async def do_it(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        habit: Habit,
        archival_reason: JupiterArchivalReason,
    ) -> None:
        """Archive a habit, its inbox tasks, and all else that hangs off it.

        Callers must have already authorized write access to the habit via ACL.
        """
        if habit.archived:
            return

        inbox_tasks_to_archive = await uow.get(
            InboxTaskRepository
        ).find_all_for_owner_created_desc(
            allow_archived=False,
            owner=EntityLink.std(NamedEntityTag.HABIT.value, habit.ref_id),
        )
        inbox_task_archive_service = InboxTaskArchiveService()
        for inbox_task in inbox_tasks_to_archive:
            await inbox_task_archive_service.do_it(
                ctx, uow, inbox_task, archival_reason
            )

        # The rest of what it owns (its inactive periods, time blocks, note,
        # links and publishing) goes with it the generic way.
        await generic_crown_archiver(
            ctx, uow, progress_reporter, Habit, habit.ref_id, archival_reason
        )
