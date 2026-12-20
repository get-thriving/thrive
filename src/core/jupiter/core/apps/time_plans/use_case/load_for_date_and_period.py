"""Retrieve details about a time plan."""

from jupiter.core.app import AppCore
from jupiter.core.apps.time_plans.domain import TimePlanDomain
from jupiter.core.apps.time_plans.root import (
    TimePlan,
    TimePlanRepository,
)
from jupiter.core.common import schedules
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.config import JupiterLoggedInReadonlyContext
from jupiter.core.crown_entity_support import (
    JupiterFindCrownEntityArgs,
    JupiterFindCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import readonly_use_case
from jupiter.framework.use_case_io import (
    UseCaseResultBase,
    use_case_args,
    use_case_result,
)


@use_case_args
class TimePlanLoadForDateAndPeriodArgs(JupiterFindCrownEntityArgs):
    """Args."""

    right_now: ADate
    period: RecurringTaskPeriod
    allow_archived: bool | None


@use_case_result
class TimePlanLoadForDateAndPeriodResult(UseCaseResultBase):
    """Result."""

    time_plan: TimePlan | None
    sub_period_time_plans: list[TimePlan]


@readonly_use_case(
    WorkspaceFeature.TIME_PLANS, only_for_component=[AppCore.WEBUI, AppCore.API]
)
class TimePlanLoadForTimeDateAndPeriodUseCase(
    JupiterFindCrownEntityUseCase[
        TimePlanLoadForDateAndPeriodArgs, TimePlanLoadForDateAndPeriodResult
    ]
):
    """The command for loading details about a time plan."""

    async def _perform_transactional_read(
        self,
        uow: DomainUnitOfWork,
        context: JupiterLoggedInReadonlyContext,
        args: TimePlanLoadForDateAndPeriodArgs,
    ) -> TimePlanLoadForDateAndPeriodResult:
        """Execute the command's actions."""
        allow_archived = args.allow_archived or False
        workspace = context.workspace
        time_plan_domain = await uow.get_for(TimePlanDomain).load_by_parent(
            workspace.ref_id
        )

        schedule = schedules.get_schedule(
            period=args.period,
            name=EntityName("Test"),
            right_now=args.right_now.to_timestamp_at_end_of_day(),
        )

        all_time_plans = await uow.get(TimePlanRepository).find_all_in_range(
            parent_ref_id=time_plan_domain.ref_id,
            allow_archived=allow_archived,
            filter_periods=[args.period, *args.period.all_smaller_periods],
            filter_start_date=schedule.first_day,
            filter_end_date=schedule.end_day,
        )

        accessible_time_plan_ref_ids = set(
            await self.find_accessible_ref_ids(
                uow, context.user.ref_id, TimePlan, allow_archived=allow_archived
            )
        )
        all_time_plans = [
            time_plan
            for time_plan in all_time_plans
            if time_plan.ref_id in accessible_time_plan_ref_ids
        ]

        return TimePlanLoadForDateAndPeriodResult(
            # A live plan before any archived one for the same period.
            time_plan=next(
                (
                    tp
                    for tp in sorted(all_time_plans, key=lambda tp: tp.archived)
                    if tp.period == args.period
                ),
                None,
            ),
            sub_period_time_plans=[
                tp for tp in all_time_plans if tp.period != args.period
            ],
        )
