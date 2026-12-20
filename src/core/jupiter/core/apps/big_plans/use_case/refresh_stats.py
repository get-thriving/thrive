"""A use case for refreshing stats for a big plan."""

from jupiter.core.apps.big_plans.root import BigPlan
from jupiter.core.common.sub.access.sub.status.service.find_workspace_for_entity import (
    FindWorkspaceForEntityService,
)
from jupiter.core.config import JupiterLoggedInMutationContext
from jupiter.core.crown_entity_support import (
    JupiterUpdateCrownEntityArgs,
    JupiterUpdateCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.stats.service.stats import StatsService
from jupiter.core.sync_target import SyncTarget
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import mutation_use_case
from jupiter.framework.use_case_io import use_case_args


@use_case_args
class BigPlanRefreshStatsArgs(JupiterUpdateCrownEntityArgs):
    """The arguments for the big plan refresh stats use case."""

    ref_id: EntityId


@mutation_use_case(WorkspaceFeature.BIG_PLANS)
class BigPlanRefreshStatsUseCase(
    JupiterUpdateCrownEntityUseCase[BigPlanRefreshStatsArgs, None]
):
    """A use case for refreshing stats for a big plan."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: BigPlanRefreshStatsArgs,
    ) -> None:
        """Check the user may change the big plan."""
        await self.check_entity(uow, context.user.ref_id, BigPlan, args.ref_id)

    async def _perform_post_transactional_mutation_work(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: BigPlanRefreshStatsArgs,
        result: None,
    ) -> None:
        """Work the stats out again, once the transaction has let go of the database.

        They are worked out in the workspace the big plan sits in, which for a
        shared one is its owner's and not that of the one asking.
        """
        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            big_plan = await uow.get_for(BigPlan).load_by_id(args.ref_id)
            workspace_ref_id = await FindWorkspaceForEntityService(
                self._concept_registry
            ).do_it(uow, big_plan)
            workspace = (
                context.workspace
                if workspace_ref_id == context.workspace.ref_id
                else await uow.get_for(Workspace).load_by_id(workspace_ref_id)
            )

        stats_service = StatsService(
            domain_storage_engine=self._ports.domain_storage_engine,
        )

        await stats_service.do_it(
            ctx=context.domain_context,
            progress_reporter=progress_reporter,
            user=context.user,
            workspace=workspace,
            today=self._time_provider.get_current_date(),
            stats_targets=[SyncTarget.BIG_PLANS],
            filter_big_plan_ref_ids=[args.ref_id],
            filter_habit_ref_ids=None,
            filter_journal_ref_ids=None,
        )
