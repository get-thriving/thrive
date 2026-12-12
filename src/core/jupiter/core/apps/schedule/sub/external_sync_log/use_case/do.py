"""Use case for syncing a schedule once."""

from jupiter.core.apps.schedule.service.external_sync_service import (
    ScheduleExternalSyncService,
)
from jupiter.core.config import (
    JupiterLoggedInMutationContext,
    JupiterLoggedInMutationUseCase,
)
from jupiter.core.crown_entity_writer import AclCrownEntityWriter
from jupiter.core.features import WorkspaceFeature
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.progress_reporter.reporter import ProgressReporter
from jupiter.framework.use_case import (
    mutation_use_case,
)
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args


@use_case_args
class ScheduleExternalSyncDoArgs(UseCaseArgsBase):
    """ScheduleExternalSyncDoArgs."""

    today: ADate | None
    sync_even_if_not_modified: bool
    filter_schedule_stream_ref_id: list[EntityId] | None


@mutation_use_case(WorkspaceFeature.SCHEDULE)
class ScheduleExternalSyncDoUseCase(
    JupiterLoggedInMutationUseCase[ScheduleExternalSyncDoArgs, None]
):
    """The command for doing a sync."""

    # It makes new things for the user, which needs a license in force.
    requires_license = True

    async def _perform_mutation(
        self,
        progress_reporter: ProgressReporter,
        context: JupiterLoggedInMutationContext,
        args: ScheduleExternalSyncDoArgs,
    ) -> None:
        """Execute the command's action."""
        workspace = context.workspace
        sync_service = ScheduleExternalSyncService(
            time_provider=self._time_provider,
            realm_codec_registry=self._realm_codec_registry,
            domain_storage_engine=self._ports.domain_storage_engine,
            crown_entity_writer=AclCrownEntityWriter(self._concept_registry),
        )
        today = args.today or self._time_provider.get_current_date()
        await sync_service.do_it(
            context.domain_context,
            progress_reporter,
            workspace,
            context.user,
            today,
            args.sync_even_if_not_modified,
            args.filter_schedule_stream_ref_id,
        )
