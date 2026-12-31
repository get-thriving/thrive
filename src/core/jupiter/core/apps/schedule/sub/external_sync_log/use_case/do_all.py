"""The commnad for syncing a schedule once."""

import logging

from jupiter.core.apps.schedule.service.external_sync_service import (
    ScheduleExternalSyncService,
)
from jupiter.core.config import (
    JupiterBackgroundMutationContext,
    JupiterBackgroundMutationUseCase,
)
from jupiter.core.crown_entity_writer import AclCrownEntityWriter
from jupiter.core.licensing.service.resolve_access import ResolveAccessService
from jupiter.core.user_workspace_link.user_workspace_link import UserWorkspaceLink
from jupiter.core.users.root import User
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args

LOGGER = logging.getLogger(__name__)


@use_case_args
class ScheduleExternalSyncDoAllArgs(UseCaseArgsBase):
    """ScheduleExternalSyncDoArgs."""


class ScheduleExternalSyncDoAllUseCase(
    JupiterBackgroundMutationUseCase[ScheduleExternalSyncDoAllArgs, None]
):
    """The command for doing a sync.

    A workspace whose access is read-only is skipped, so that it stops growing
    along with what its user can do.
    """

    async def _execute(
        self,
        context: JupiterBackgroundMutationContext,
        args: ScheduleExternalSyncDoAllArgs,
    ) -> None:
        """Execute the command's action."""
        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            workspaces = await uow.get_for(Workspace).find_all(allow_archived=False)
            users = await uow.get_for(User).find_all(allow_archived=False)
            users_by_id = {u.ref_id: u for u in users}
            user_workspace_links = await uow.get_for(UserWorkspaceLink).find_all(
                allow_archived=False
            )
            users_id_by_workspace_id = {
                uwl.workspace_ref_id: uwl.user_ref_id for uwl in user_workspace_links
            }

        sync_service = ScheduleExternalSyncService(
            time_provider=self._time_provider,
            realm_codec_registry=self._realm_codec_registry,
            domain_storage_engine=self._ports.domain_storage_engine,
            crown_entity_writer=AclCrownEntityWriter(self._concept_registry),
        )

        LOGGER.info(
            "schedule_external_sync_do_all starting workspace_count=%d",
            len(workspaces),
        )
        access_service = ResolveAccessService(self._global_properties.hosting)
        processed = 0
        failed = 0
        skipped = 0

        for workspace in workspaces:
            LOGGER.info(
                "schedule_external_sync_do_all workspace ref_id=%s",
                workspace.ref_id.as_int(),
            )
            user = users_by_id[users_id_by_workspace_id[workspace.ref_id]]
            try:
                async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
                    access = await access_service.do_it(
                        uow, user, context.domain_context.action_timestamp
                    )
                if access.is_read_only:
                    skipped += 1
                    LOGGER.info(
                        "schedule_external_sync_do_all skipping read-only workspace "
                        "ref_id=%s",
                        workspace.ref_id,
                    )
                    continue
                progress_reporter = self._progress_reporter_factory.new_reporter(
                    "nothing"
                )
                await sync_service.do_it(
                    ctx=context.domain_context,
                    progress_reporter=progress_reporter,
                    workspace=workspace,
                    user=user,
                    today=self._time_provider.get_current_date(),
                    sync_even_if_not_modified=False,
                    filter_schedule_stream_ref_id=None,
                )
            except Exception:
                failed += 1
                LOGGER.exception(
                    "schedule_external_sync_do_all failed for workspace ref_id=%s; "
                    "skipping and continuing with remaining workspaces",
                    workspace.ref_id,
                )
                continue
            processed += 1

        LOGGER.info(
            "schedule_external_sync_do_all finished workspace_count=%d processed=%d "
            "failed=%d skipped=%d",
            len(workspaces),
            processed,
            failed,
            skipped,
        )
