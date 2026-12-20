"""The command for updating a metric's properties."""

import typing

from jupiter.core.apps.metrics.direction import MetricDirection
from jupiter.core.apps.metrics.name import MetricName
from jupiter.core.apps.metrics.root import Metric
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common import schedules
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.entity_icon import EntityIcon
from jupiter.core.common.recurring_task_due_at_day import RecurringTaskDueAtDay
from jupiter.core.common.recurring_task_due_at_month import RecurringTaskDueAtMonth
from jupiter.core.common.recurring_task_gen_params import RecurringTaskGenParams
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import (
    Schedulability,
    build_scheduling_params_update,
)
from jupiter.core.common.sub.inbox_tasks.collection import InboxTaskCollection
from jupiter.core.common.sub.inbox_tasks.root import (
    InboxTask,
    InboxTaskRepository,
)
from jupiter.core.common.sub.inbox_tasks.service.archive import InboxTaskArchiveService
from jupiter.core.config import JupiterLoggedInMutationContext
from jupiter.core.crown_entity_support import (
    JupiterUpdateCrownEntityArgs,
    JupiterUpdateCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.gen.service.gen import GenService
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.sync_target import SyncTarget
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.timestamp import Timestamp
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
class MetricUpdateArgs(JupiterUpdateCrownEntityArgs):
    """MetricUpdate args."""

    ref_id: EntityId
    name: UpdateAction[MetricName]
    is_key: UpdateAction[bool]
    icon: UpdateAction[EntityIcon | None]
    collection_period: UpdateAction[RecurringTaskPeriod | None]
    collection_eisen: UpdateAction[Eisen | None]
    collection_difficulty: UpdateAction[Difficulty | None]
    collection_actionable_from_day: UpdateAction[RecurringTaskDueAtDay | None]
    collection_actionable_from_month: UpdateAction[RecurringTaskDueAtMonth | None]
    collection_due_at_day: UpdateAction[RecurringTaskDueAtDay | None]
    collection_due_at_month: UpdateAction[RecurringTaskDueAtMonth | None]
    metric_direction: UpdateAction[MetricDirection]
    schedulability: UpdateAction[Schedulability]
    scheduling_event_duration_mins: UpdateAction[int | None]
    scheduling_event_count: UpdateAction[int | None]


@use_case_result
class MetricUpdateResult(UseCaseResultBase):
    """MetricUpdate result."""

    updated_metric: Metric
    updated_inbox_tasks: list[InboxTask]


@mutation_use_case(WorkspaceFeature.METRICS)
class MetricUpdateUseCase(
    JupiterUpdateCrownEntityUseCase[MetricUpdateArgs, MetricUpdateResult]
):
    """The command for updating a metric's properties."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: MetricUpdateArgs,
    ) -> MetricUpdateResult:
        """Execute the command's action."""
        workspace = context.workspace

        metric = await self.load_entity(uow, context.user.ref_id, Metric, args.ref_id)

        # Change the metrics
        collection_params: UpdateAction[RecurringTaskGenParams | None]
        if (
            args.collection_period.should_change
            or args.collection_eisen.should_change
            or args.collection_difficulty.should_change
            or args.collection_actionable_from_day.should_change
            or args.collection_actionable_from_month.should_change
            or args.collection_due_at_day.should_change
            or args.collection_due_at_month.should_change
        ):
            new_collection_period = None
            if args.collection_period.should_change:
                new_collection_period = args.collection_period.just_the_value
            elif metric.collection_params is not None:
                new_collection_period = metric.collection_params.period

            if new_collection_period is not None:
                new_collection_eisen = Eisen.REGULAR
                if args.collection_eisen.should_change:
                    new_collection_eisen = (
                        args.collection_eisen.just_the_value or Eisen.REGULAR
                    )
                elif metric.collection_params is not None:
                    new_collection_eisen = metric.collection_params.eisen

                new_collection_difficulty = Difficulty.EASY
                if args.collection_difficulty.should_change:
                    new_collection_difficulty = (
                        args.collection_difficulty.just_the_value or Difficulty.EASY
                    )
                elif metric.collection_params is not None:
                    new_collection_difficulty = metric.collection_params.difficulty

                new_collection_actionable_from_day = None
                if args.collection_actionable_from_day.should_change:
                    new_collection_actionable_from_day = (
                        args.collection_actionable_from_day.just_the_value
                    )
                elif metric.collection_params is not None:
                    new_collection_actionable_from_day = (
                        metric.collection_params.actionable_from_day
                    )

                new_collection_actionable_from_month = None
                if args.collection_actionable_from_month.should_change:
                    new_collection_actionable_from_month = (
                        args.collection_actionable_from_month.just_the_value
                    )
                elif metric.collection_params is not None:
                    new_collection_actionable_from_month = (
                        metric.collection_params.actionable_from_month
                    )

                new_collection_due_at_day = None
                if args.collection_due_at_day.should_change:
                    new_collection_due_at_day = (
                        args.collection_due_at_day.just_the_value
                    )
                elif metric.collection_params is not None:
                    new_collection_due_at_day = metric.collection_params.due_at_day

                new_collection_due_at_month = None
                if args.collection_due_at_month.should_change:
                    new_collection_due_at_month = (
                        args.collection_due_at_month.just_the_value
                    )
                elif metric.collection_params is not None:
                    new_collection_due_at_month = metric.collection_params.due_at_month

                collection_params = UpdateAction.change_to(
                    RecurringTaskGenParams(
                        period=new_collection_period,
                        eisen=new_collection_eisen,
                        difficulty=new_collection_difficulty,
                        actionable_from_day=new_collection_actionable_from_day,
                        actionable_from_month=new_collection_actionable_from_month,
                        due_at_day=new_collection_due_at_day,
                        due_at_month=new_collection_due_at_month,
                        skip_rule=None,
                    ),
                )
            else:
                collection_params = UpdateAction.change_to(None)
        else:
            collection_params = UpdateAction.do_nothing()

        await uow.get_for(InboxTaskCollection).load_by_parent(
            workspace.ref_id,
        )

        metric_collection_tasks = await uow.get(
            InboxTaskRepository
        ).find_all_for_owner_created_desc(
            allow_archived=True,
            owner=EntityLink.std(NamedEntityTag.METRIC.value, metric.ref_id),
        )

        metric_scheduling_params = build_scheduling_params_update(
            metric.scheduling_params,
            args.schedulability,
            args.scheduling_event_duration_mins,
            args.scheduling_event_count,
            args.collection_difficulty.or_else(
                metric.collection_params.difficulty
                if metric.collection_params
                else None
            ),
        )

        metric = metric.update(
            context.domain_context,
            name=args.name,
            is_key=args.is_key,
            icon=args.icon,
            collection_params=collection_params,
            scheduling_params=metric_scheduling_params,
            metric_direction=args.metric_direction,
        )

        metric = await uow.get_for(Metric).save(metric)
        await progress_reporter.mark_updated(metric)

        updated_inbox_tasks: list[InboxTask] = []
        # Change the inbox tasks
        if metric.collection_params is None:
            # Situation 1: we need to get rid of any existing collection metrics because there's no collection anymore.
            inbox_task_archive_service = InboxTaskArchiveService()
            for inbox_task in metric_collection_tasks:
                await inbox_task_archive_service.do_it(
                    context.domain_context,
                    uow,
                    inbox_task,
                    JupiterArchivalReason.USER,
                )
        else:
            # Situation 2: we need to update the existing metrics.
            for inbox_task in metric_collection_tasks:
                schedule = schedules.get_schedule(
                    metric.collection_params.period,
                    metric.name,
                    typing.cast(Timestamp, inbox_task.recurring_gen_right_now),
                    None,
                    metric.collection_params.actionable_from_day,
                    metric.collection_params.actionable_from_month,
                    metric.collection_params.due_at_day,
                    metric.collection_params.due_at_month,
                )

                inbox_task = inbox_task.update_link_to_metric(
                    ctx=context.domain_context,
                    name=schedule.full_name,
                    recurring_timeline=schedule.timeline,
                    eisen=metric.collection_params.eisen,
                    difficulty=metric.collection_params.difficulty,
                    actionable_date=schedule.actionable_date,
                    due_time=schedule.due_date,
                )

                inbox_task = await uow.get_for(InboxTask).save(inbox_task)
                updated_inbox_tasks.append(inbox_task)

        return MetricUpdateResult(
            updated_metric=metric, updated_inbox_tasks=updated_inbox_tasks
        )

    async def _perform_post_transactional_mutation_work(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: MetricUpdateArgs,
        result: MetricUpdateResult,
    ) -> None:
        """Generate the metric's tasks, once the transaction has let go of the database.

        They are generated in the workspace the metric sits in, which for a
        shared one is its owner's and not that of the one asking.
        """
        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            metric = await uow.get_for(Metric).load_by_id(args.ref_id)
            workspace = await self.load_entity_workspace(uow, context.workspace, metric)

        await GenService(
            self._ports.domain_storage_engine,
            self._concept_registry,
        ).do_it(
            context.domain_context,
            progress_reporter=progress_reporter,
            user=context.user,
            workspace=workspace,
            gen_even_if_not_modified=False,
            today=self._time_provider.get_current_date(),
            gen_targets=[SyncTarget.METRICS],
            period=(
                [args.collection_period.just_the_value]
                if (
                    args.collection_period.should_change
                    and args.collection_period.just_the_value is not None
                )
                else None
            ),
            filter_metric_ref_ids=[args.ref_id],
        )
