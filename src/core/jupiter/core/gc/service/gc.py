"""Garbage collect a workspace."""

from collections.abc import Iterable
from typing import Final

from jupiter.core.apps.big_plans.collection import BigPlanCollection
from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.apps.big_plans.service.archive import BigPlanArchiveService
from jupiter.core.apps.todo.root import TodoTask
from jupiter.core.apps.todo.service.archive import TodoTaskArchiveService
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.inbox_tasks.collection import InboxTaskCollection
from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.common.sub.inbox_tasks.service.archive import InboxTaskArchiveService
from jupiter.core.crown_entity_reader import AclCrownEntityReader
from jupiter.core.features import WorkspaceFeature
from jupiter.core.gc.log import GCLog
from jupiter.core.gc.log_entry import GCLogEntry
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.push_integrations.group import PushIntegrationGroup
from jupiter.core.push_integrations.sub.email.service.archive import (
    EmailTaskArchiveService,
)
from jupiter.core.push_integrations.sub.email.task import EmailTask
from jupiter.core.push_integrations.sub.email.task_collection import EmailTaskCollection
from jupiter.core.push_integrations.sub.slack.service.archive import (
    SlackTaskArchiveService,
)
from jupiter.core.push_integrations.sub.slack.task import SlackTask
from jupiter.core.push_integrations.sub.slack.task_collection import SlackTaskCollection
from jupiter.core.sync_target import SyncTarget
from jupiter.core.users.root import User
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.context import DomainContext
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import (
    DomainStorageEngine,
    DomainUnitOfWork,
)
from jupiter.framework.time_provider import TimeProvider


class GCService:
    """Shared service for performing garbage collection."""

    _time_provider: Final[TimeProvider]
    _domain_storage_engine: Final[DomainStorageEngine]

    def __init__(
        self,
        time_provider: TimeProvider,
        domain_storage_engine: DomainStorageEngine,
    ) -> None:
        """Constructor."""
        self._time_provider = time_provider
        self._domain_storage_engine = domain_storage_engine

    async def do_it(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        user: User,
        workspace: Workspace,
        gc_targets: list[SyncTarget],
    ) -> None:
        """Execute the service's action."""
        async with self._domain_storage_engine.get_unit_of_work() as uow:
            gc_log = await uow.get_for(GCLog).load_by_parent(workspace.ref_id)
            gc_log_entry = GCLogEntry.new_log_entry(
                ctx,
                gc_log_ref_id=gc_log.ref_id,
                gc_targets=gc_targets,
            )
            gc_log_entry = await uow.get_for(GCLogEntry).create(gc_log_entry)

            inbox_task_collection = await uow.get_for(
                InboxTaskCollection
            ).load_by_parent(
                workspace.ref_id,
            )
            big_plan_collection = await uow.get_for(BigPlanCollection).load_by_parent(
                workspace.ref_id,
            )
            push_integration_group = await uow.get_for(
                PushIntegrationGroup
            ).load_by_parent(
                workspace.ref_id,
            )
            slack_task_collection = await uow.get_for(
                SlackTaskCollection
            ).load_by_parent(
                push_integration_group.ref_id,
            )
            email_task_collection = await uow.get_for(
                EmailTaskCollection
            ).load_by_parent(
                push_integration_group.ref_id,
            )

        if (
            workspace.is_feature_available(WorkspaceFeature.TODO_TASK)
            and SyncTarget.TODO_TASKS in gc_targets
        ):
            async with progress_reporter.section("Inbox Tasks"):
                async with progress_reporter.section(
                    "Archiving all done inbox tasks",
                ):
                    async with self._domain_storage_engine.get_unit_of_work() as uow:
                        inbox_tasks = await uow.get_for(InboxTask).find_all(
                            parent_ref_id=inbox_task_collection.ref_id,
                            allow_archived=False,
                        )
                    gc_log_entry = await self._archive_done_inbox_tasks(
                        ctx,
                        progress_reporter,
                        user,
                        inbox_tasks,
                        gc_log_entry,
                    )

        if (
            workspace.is_feature_available(WorkspaceFeature.BIG_PLANS)
            and SyncTarget.BIG_PLANS in gc_targets
        ):
            async with progress_reporter.section("Big Plans"):
                async with progress_reporter.section(
                    "Archiving all done big plans",
                ):
                    async with self._domain_storage_engine.get_unit_of_work() as uow:
                        reader = AclCrownEntityReader(uow, user.ref_id)
                        big_plans = await reader.find_all_entities(
                            BigPlan,
                            parent_ref_id=big_plan_collection.ref_id,
                            allow_archived=False,
                        )
                gc_log_entry = await self._archive_done_big_plans(
                    ctx,
                    uow,
                    progress_reporter,
                    big_plans,
                    gc_log_entry,
                )

        if (
            workspace.is_feature_available(WorkspaceFeature.SLACK_TASKS)
            and SyncTarget.SLACK_TASKS in gc_targets
        ):
            async with progress_reporter.section("Slack Tasks"):
                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    reader = AclCrownEntityReader(uow, user.ref_id)
                    slack_tasks = await reader.find_all_entities(
                        SlackTask,
                        parent_ref_id=slack_task_collection.ref_id,
                        allow_archived=False,
                    )
                    inbox_tasks = await uow.get_for(InboxTask).find_all_generic(
                        parent_ref_id=inbox_task_collection.ref_id,
                        allow_archived=True,
                        owner=[
                            EntityLink.std(NamedEntityTag.SLACK_TASK.value, st.ref_id)
                            for st in slack_tasks
                        ],
                    )
                gc_log_entry = await self._archive_slack_tasks_whose_inbox_tasks_are_completed_or_archived(
                    ctx,
                    progress_reporter,
                    slack_tasks,
                    inbox_tasks,
                    gc_log_entry,
                )

        if (
            workspace.is_feature_available(WorkspaceFeature.EMAIL_TASKS)
            and SyncTarget.EMAIL_TASKS in gc_targets
        ):
            async with progress_reporter.section("Email Tasks"):
                async with self._domain_storage_engine.get_unit_of_work() as uow:
                    reader = AclCrownEntityReader(uow, user.ref_id)
                    email_tasks = await reader.find_all_entities(
                        EmailTask,
                        parent_ref_id=email_task_collection.ref_id,
                        allow_archived=False,
                    )
                    inbox_tasks = await uow.get_for(InboxTask).find_all_generic(
                        parent_ref_id=inbox_task_collection.ref_id,
                        allow_archived=True,
                        owner=[
                            EntityLink.std(NamedEntityTag.EMAIL_TASK.value, et.ref_id)
                            for et in email_tasks
                        ],
                    )
                gc_log_entry = await self._archive_email_tasks_whose_inbox_tasks_are_completed_or_archived(
                    ctx,
                    progress_reporter,
                    email_tasks,
                    inbox_tasks,
                    gc_log_entry,
                )

        async with self._domain_storage_engine.get_unit_of_work() as uow:
            gc_log_entry = gc_log_entry.close(ctx)
            gc_log_entry = await uow.get_for(GCLogEntry).save(gc_log_entry)

    async def _archive_done_inbox_tasks(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        user: User,
        inbox_tasks: Iterable[InboxTask],
        gc_log_entry: GCLogEntry,
    ) -> GCLogEntry:
        inbox_task_archive_service = InboxTaskArchiveService()
        todo_task_archive_service = TodoTaskArchiveService()
        archived_todo_task_ref_ids: set[str] = set()

        for inbox_task in inbox_tasks:
            if not inbox_task.status.is_completed:
                continue
            async with self._domain_storage_engine.get_unit_of_work() as uow:
                if inbox_task.owner.the_type == NamedEntityTag.TODO_TASK.value:
                    reader = AclCrownEntityReader(uow, user.ref_id)
                    todo_ref_id = inbox_task.owner.ref_id
                    todo_ref_id_as_str = str(todo_ref_id)
                    todo_task = await reader.load_entity(
                        TodoTask,
                        todo_ref_id,
                        allow_archived=True,
                    )

                    # Always make sure the parent todo is archived first.
                    if (
                        not todo_task.archived
                        and todo_ref_id_as_str not in archived_todo_task_ref_ids
                    ):
                        todo_task = await todo_task_archive_service.do_it(
                            ctx,
                            uow,
                            progress_reporter,
                            todo_task,
                            JupiterArchivalReason.GC,
                        )
                        gc_log_entry = gc_log_entry.add_entity(
                            ctx,
                            todo_task,
                        )

                    archived_todo_task_ref_ids.add(todo_ref_id_as_str)
                else:
                    await inbox_task_archive_service.do_it(
                        ctx,
                        uow,
                        inbox_task,
                        JupiterArchivalReason.GC,
                    )
                    inbox_task = await uow.get_for(InboxTask).load_by_id(
                        inbox_task.ref_id,
                        allow_archived=True,
                    )

            gc_log_entry = gc_log_entry.add_entity(ctx, inbox_task)

        return gc_log_entry

    async def _archive_done_big_plans(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        big_plans: Iterable[BigPlan],
        gc_log_entry: GCLogEntry,
    ) -> GCLogEntry:
        """Archive the done big plans."""
        big_plan_archive_service = BigPlanArchiveService()

        for big_plan in big_plans:
            if not big_plan.status.is_completed:
                continue
            async with self._domain_storage_engine.get_unit_of_work() as uow:
                result = await big_plan_archive_service.do_it(
                    ctx, uow, progress_reporter, big_plan, JupiterArchivalReason.GC
                )

            gc_log_entry = gc_log_entry.add_entity(
                ctx,
                big_plan,
            )
            for archived_inbox_task in result.archived_inbox_tasks:
                gc_log_entry = gc_log_entry.add_entity(
                    ctx,
                    archived_inbox_task,
                )

        return gc_log_entry

    async def _archive_slack_tasks_whose_inbox_tasks_are_completed_or_archived(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        slack_tasks: list[SlackTask],
        inbox_tasks: list[InboxTask],
        gc_log_entry: GCLogEntry,
    ) -> GCLogEntry:
        slack_tasks_by_ref_id = {st.ref_id: st for st in slack_tasks}
        slack_task_arhive_service = SlackTaskArchiveService()

        # A task can have several inbox tasks: it is archived once, for the first.
        archived_slack_task_ref_ids: set[EntityId] = set()
        for inbox_task in inbox_tasks:
            if not (inbox_task.status.is_completed or inbox_task.archived):
                continue
            if inbox_task.owner.ref_id in archived_slack_task_ref_ids:
                continue
            archived_slack_task_ref_ids.add(inbox_task.owner.ref_id)
            slack_task = slack_tasks_by_ref_id[inbox_task.owner.ref_id]
            async with self._domain_storage_engine.get_unit_of_work() as uow:
                result = await slack_task_arhive_service.do_it(
                    ctx,
                    uow,
                    progress_reporter,
                    slack_task,
                    JupiterArchivalReason.GC,
                )

            gc_log_entry = gc_log_entry.add_entity(
                ctx,
                slack_task,
            )
            for archived_inbox_task in result.archived_inbox_tasks:
                gc_log_entry = gc_log_entry.add_entity(
                    ctx,
                    archived_inbox_task,
                )

        return gc_log_entry

    async def _archive_email_tasks_whose_inbox_tasks_are_completed_or_archived(
        self,
        ctx: DomainContext,
        progress_reporter: ProgressReporter,
        email_tasks: list[EmailTask],
        inbox_tasks: list[InboxTask],
        gc_log_entry: GCLogEntry,
    ) -> GCLogEntry:
        email_tasks_by_ref_id = {st.ref_id: st for st in email_tasks}
        email_task_arhive_service = EmailTaskArchiveService()

        # A task can have several inbox tasks: it is archived once, for the first.
        archived_email_task_ref_ids: set[EntityId] = set()
        for inbox_task in inbox_tasks:
            if not (inbox_task.status.is_completed or inbox_task.archived):
                continue
            if inbox_task.owner.ref_id in archived_email_task_ref_ids:
                continue
            archived_email_task_ref_ids.add(inbox_task.owner.ref_id)
            email_task = email_tasks_by_ref_id[inbox_task.owner.ref_id]
            async with self._domain_storage_engine.get_unit_of_work() as uow:
                result = await email_task_arhive_service.do_it(
                    ctx, uow, progress_reporter, email_task, JupiterArchivalReason.GC
                )

            gc_log_entry = gc_log_entry.add_entity(
                ctx,
                email_task,
            )
            for archived_inbox_task in result.archived_inbox_tasks:
                gc_log_entry = gc_log_entry.add_entity(
                    ctx,
                    archived_inbox_task,
                )

        return gc_log_entry
