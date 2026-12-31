"""Shared service for archiving a todo task."""

from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.inbox_tasks.root import InboxTaskRepository
from jupiter.core.common.sub.inbox_tasks.service.archive import InboxTaskArchiveService
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.context import DomainContext
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.utils.generic_crown_archiver import generic_crown_archiver


class TodoTaskArchiveService:
    """Shared service for archiving a todo task."""

    async def do_it(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        todo_task: TodoTask,
        archival_reason: JupiterArchivalReason,
    ) -> TodoTask:
        """Execute the service's action.

        Callers must have already authorized write access to the todo task via ACL.
        """
        if todo_task.archived:
            return todo_task

        linked_inbox_tasks = await uow.get(
            InboxTaskRepository
        ).find_all_for_owner_created_desc(
            owner=EntityLink.std(NamedEntityTag.TODO_TASK.value, todo_task.ref_id),
            allow_archived=True,
        )

        inbox_task_archive_service = InboxTaskArchiveService()
        for linked_inbox_task in linked_inbox_tasks:
            await inbox_task_archive_service.do_it(
                ctx,
                uow,
                linked_inbox_task,
                archival_reason,
            )

        # The rest of what it owns (its note, links and publishing) goes with
        # it the generic way.
        await generic_crown_archiver(
            ctx, uow, progress_reporter, TodoTask, todo_task.ref_id, archival_reason
        )
        return await uow.get_for(TodoTask).load_by_id(
            todo_task.ref_id, allow_archived=True
        )
