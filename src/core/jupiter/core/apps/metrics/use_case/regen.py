"""A use case for regenerating tasks associated with metrics."""

from jupiter.core.apps.metrics.root import Metric
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
)
from jupiter.core.crown_entity_support import (
    JupiterUpdateCrownEntityArgs,
    JupiterUpdateCrownEntityUseCase,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.gen.service.gen import GenService
from jupiter.core.sync_target import SyncTarget
from jupiter.core.user_workspace_link.service.load_workspace_today import (
    LoadWorkspaceTodayService,
)
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.use_case import (
    mutation_use_case,
)
from jupiter.framework.use_case_io import use_case_args


@use_case_args
class MetricRegenArgs(JupiterUpdateCrownEntityArgs):
    """The arguments for the metric regen use case."""

    ref_id: EntityId


@mutation_use_case(WorkspaceFeature.METRICS)
class MetricRegenUseCase(JupiterUpdateCrownEntityUseCase[MetricRegenArgs, None]):
    """A use case for regenerating tasks associated with metrics."""

    async def _perform_transactional_mutation(
        self,
        uow: DomainUnitOfWork,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: MetricRegenArgs,
    ) -> None:
        """Perform the mutation."""
        await self.check_entity(uow, context.user.ref_id, Metric, args.ref_id)

    async def _perform_post_transactional_mutation_work(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: MetricRegenArgs,
        result: None,
    ) -> None:
        """Generate the metric's tasks, once the transaction has let go of the database.

        They are generated in the workspace the metric sits in, which for a
        shared one is its owner's and not that of the one asking.
        """
        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            metric = await uow.get_for(Metric).load_by_id(args.ref_id)
            workspace = await self.load_entity_workspace(uow, context.workspace, metric)
            today = await LoadWorkspaceTodayService().do_it(
                uow, workspace.ref_id, context.domain_context.action_timestamp
            )

        await GenService(
            self._ports.domain_storage_engine,
            self._concept_registry,
        ).do_it(
            ctx=context.domain_context,
            progress_reporter=progress_reporter,
            user=context.user,
            workspace=workspace,
            gen_even_if_not_modified=True,
            today=today,
            gen_targets=[SyncTarget.METRICS],
            period=None,
            filter_metric_ref_ids=[args.ref_id],
        )
