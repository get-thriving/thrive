"""Shared service for archiving a habit stack."""

from jupiter.core.apps.habits.sub.stack.root import HabitStack
from jupiter.core.apps.habits.sub.stack.service.clear_habits import (
    HabitStackClearHabitsService,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.framework.context import DomainContext
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.utils.generic_crown_archiver import generic_crown_archiver


class HabitStackArchiveService:
    """Shared service for archiving a habit stack."""

    async def do_it(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        habit_stack: HabitStack,
        archival_reason: JupiterArchivalReason,
    ) -> None:
        """Archive a stack and detach it from member habits.

        Its note, links and publishing go with it the generic way.
        """
        if habit_stack.archived:
            return
        await HabitStackClearHabitsService().do_it(
            ctx, uow, progress_reporter, habit_stack
        )
        await generic_crown_archiver(
            ctx,
            uow,
            progress_reporter,
            HabitStack,
            habit_stack.ref_id,
            archival_reason,
        )
