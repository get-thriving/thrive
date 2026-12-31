"""The command for updating a metric's properties."""

from jupiter.core.apps.metrics.direction import MetricDirection
from jupiter.core.apps.metrics.name import MetricName
from jupiter.core.apps.metrics.root import Metric
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.entity_icon import EntityIcon
from jupiter.core.common.recurring_task_due_at_day import RecurringTaskDueAtDay
from jupiter.core.common.recurring_task_due_at_month import RecurringTaskDueAtMonth
from jupiter.core.common.recurring_task_gen_params import (
    build_gen_params_update,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import (
    Schedulability,
    build_scheduling_params_update,
)
from jupiter.core.config import JupiterLoggedInMutationContext
from jupiter.core.crown_entity_support import (
    JupiterUpdateCrownEntityArgs,
    JupiterUpdateCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.framework.base.entity_id import EntityId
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
        metric = await self.load_entity(uow, context.user.ref_id, Metric, args.ref_id)

        # Change the metrics
        collection_params = build_gen_params_update(
            metric.collection_params,
            args.collection_period,
            args.collection_eisen,
            args.collection_difficulty,
            args.collection_actionable_from_day,
            args.collection_actionable_from_month,
            args.collection_due_at_day,
            args.collection_due_at_month,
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

        # Only the metric changes: its tasks catch up when it is synced
        # (ADR 0029).
        return MetricUpdateResult(updated_metric=metric)
