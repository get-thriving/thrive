"""Shared service for removing a todo task."""

from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.common.sub.inbox_tasks.root import InboxTaskRepository
from jupiter.core.common.sub.inbox_tasks.service.remove import InboxTaskRemoveService
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.context import DomainContext
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.utils.generic_crown_remover import generic_crown_remover


class TodoTaskRemoveService:
    """Shared service for removing a todo task."""

    async def do_it(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        todo_task: TodoTask,
    ) -> None:
        """Execute the service's action.

        Callers must have already authorized write access to the todo task via ACL.
        """
        linked_inbox_tasks = await uow.get(
            InboxTaskRepository
        ).find_all_for_owner_created_desc(
            owner=EntityLink.std(NamedEntityTag.TODO_TASK.value, todo_task.ref_id),
            allow_archived=True,
        )

        inbox_task_remove_service = InboxTaskRemoveService()
        for linked_inbox_task in linked_inbox_tasks:
            await inbox_task_remove_service.do_it(
                ctx, uow, progress_reporter, linked_inbox_task
            )

        # The rest of what it owns (its note, links and publishing) goes with
        # it the generic way.
        await generic_crown_remover(
            ctx, uow, progress_reporter, TodoTask, todo_task.ref_id
        )
