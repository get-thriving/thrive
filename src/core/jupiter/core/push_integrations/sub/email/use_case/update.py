"""The command for updating a email task."""

from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.scheduling_params import (
    Schedulability,
    build_scheduling_params_update,
)
from jupiter.core.common.sub.inbox_tasks.collection import InboxTaskCollection
from jupiter.core.common.sub.inbox_tasks.name import InboxTaskName
from jupiter.core.common.sub.inbox_tasks.root import (
    InboxTask,
    InboxTaskRepository,
)
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.config import JupiterLoggedInMutationContext
from jupiter.core.crown_entity_support import (
    JupiterUpdateCrownEntityArgs,
    JupiterUpdateCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.gen.service.gen import GenService
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.push_integrations.extra_info import PushGenerationExtraInfo
from jupiter.core.push_integrations.sub.email.task import EmailTask
from jupiter.core.push_integrations.sub.email.user_name import EmailUserName
from jupiter.core.sync_target import SyncTarget
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.update_action import UpdateAction
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import (
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class EmailTaskUpdateArgs(JupiterUpdateCrownEntityArgs):
    """PersonFindArgs."""

    ref_id: EntityId
    from_address: UpdateAction[EmailAddress]
    from_name: UpdateAction[EmailUserName]
    to_address: UpdateAction[EmailAddress]
    subject: UpdateAction[str]
    body: UpdateAction[str]
    generation_name: UpdateAction[InboxTaskName | None]
    generation_status: UpdateAction[InboxTaskStatus | None]
    generation_eisen: UpdateAction[Eisen]
    generation_difficulty: UpdateAction[Difficulty]
    generation_actionable_date: UpdateAction[ADate | None]
    generation_due_date: UpdateAction[ADate | None]
    schedulability: UpdateAction[Schedulability]
    scheduling_event_duration_mins: UpdateAction[int | None]
    scheduling_event_count: UpdateAction[int | None]


@use_case_result
class EmailTaskUpdateResult(UseCaseResultBase):
    """EmailTaskUpdate result."""

    updated_email_task: EmailTask
    updated_inbox_task: InboxTask | None


@mutation_use_case(WorkspaceFeature.EMAIL_TASKS)
class EmailTaskUpdateUseCase(
    JupiterUpdateCrownEntityUseCase[EmailTaskUpdateArgs, EmailTaskUpdateResult]
):
    """The command for updating a email task."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: EmailTaskUpdateArgs,
    ) -> EmailTaskUpdateResult:
        """Execute the command's action."""
        user = context.user
        workspace = context.workspace

        email_task = await self.load_entity(
            uow, context.user.ref_id, EmailTask, args.ref_id
        )

        if (
            args.generation_name.should_change
            or args.generation_status.should_change
            or args.generation_eisen.should_change
            or args.generation_difficulty.should_change
            or args.generation_actionable_date.should_change
            or args.generation_due_date.should_change
        ):
            generation_extra_info = UpdateAction.change_to(
                PushGenerationExtraInfo(
                    timezone=user.timezone,
                    name=args.generation_name.or_else(
                        email_task.generation_extra_info.name,
                    ),
                    status=args.generation_status.or_else(
                        email_task.generation_extra_info.status,
                    ),
                    eisen=args.generation_eisen.or_else(
                        email_task.generation_extra_info.eisen,
                    ),
                    difficulty=args.generation_difficulty.or_else(
                        email_task.generation_extra_info.difficulty,
                    ),
                    actionable_date=args.generation_actionable_date.or_else(
                        email_task.generation_extra_info.actionable_date,
                    ),
                    due_date=args.generation_due_date.or_else(
                        email_task.generation_extra_info.due_date,
                    ),
                ),
            )
        else:
            generation_extra_info = UpdateAction.do_nothing()

        await uow.get_for(InboxTaskCollection).load_by_parent(
            workspace.ref_id,
        )
        email_task_scheduling_params = build_scheduling_params_update(
            email_task.scheduling_params,
            args.schedulability,
            args.scheduling_event_duration_mins,
            args.scheduling_event_count,
            args.generation_difficulty.or_else(
                email_task.generation_extra_info.difficulty
            ),
        )

        email_task = email_task.update(
            ctx=context.domain_context,
            from_address=args.from_address,
            from_name=args.from_name,
            to_address=args.to_address,
            subject=args.subject,
            body=args.body,
            generation_extra_info=generation_extra_info,
            scheduling_params=email_task_scheduling_params,
        )

        email_task = await uow.get_for(EmailTask).save(email_task)
        await progress_reporter.mark_updated(email_task)

        # The inbox task follows the task as it is now. It may not be there yet,
        # or be archived: the generation after this makes or leaves it.
        live_inbox_tasks = await uow.get(
            InboxTaskRepository
        ).find_all_for_owner_created_desc(
            allow_archived=False,
            owner=EntityLink.std(NamedEntityTag.EMAIL_TASK.value, email_task.ref_id),
        )
        generated_inbox_task: InboxTask | None = None
        if len(live_inbox_tasks) > 0:
            generated_inbox_task = live_inbox_tasks[0].update_link_to_email_task(
                ctx=context.domain_context,
                from_address=email_task.from_address,
                from_name=email_task.from_name,
                to_address=email_task.to_address,
                subject=email_task.subject,
                body=email_task.body,
                generation_extra_info=email_task.generation_extra_info,
            )
            generated_inbox_task = await uow.get_for(InboxTask).save(
                generated_inbox_task
            )
            await progress_reporter.mark_updated(generated_inbox_task)

        return EmailTaskUpdateResult(
            updated_email_task=email_task,
            updated_inbox_task=generated_inbox_task,
        )

    async def _perform_post_transactional_mutation_work(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: EmailTaskUpdateArgs,
        result: EmailTaskUpdateResult,
    ) -> None:
        """Execute the command's post-mutation work."""
        await GenService(
            self._ports.domain_storage_engine,
            self._concept_registry,
        ).do_it(
            context.domain_context,
            progress_reporter=progress_reporter,
            user=context.user,
            workspace=context.workspace,
            gen_even_if_not_modified=False,
            today=context.user.local_date(context.domain_context.action_timestamp),
            gen_targets=[SyncTarget.EMAIL_TASKS],
            period=None,
            filter_email_task_ref_ids=[args.ref_id],
        )
