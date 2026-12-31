"""The command for doing garbage collection for all workspaces."""

import logging

from jupiter.core.config import (
    JupiterBackgroundMutationContext,
    JupiterBackgroundMutationUseCase,
)
from jupiter.core.gc.service.gc import GCService
from jupiter.core.infer_sync_targets import infer_sync_targets_for_enabled_features
from jupiter.core.notifications.service.remove_old_log_entries import (
    RemoveOldNotificationLogEntriesService,
)
from jupiter.core.user_workspace_link.user_workspace_link import UserWorkspaceLink
from jupiter.core.users.root import User
from jupiter.core.users.sub.device.service.remove_unseen import (
    RemoveUnseenDevicesService,
)
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args

LOGGER = logging.getLogger(__name__)


@use_case_args
class GCDoAllArgs(UseCaseArgsBase):
    """GCDoAllArgs."""


class GCDoAllUseCase(JupiterBackgroundMutationUseCase[GCDoAllArgs, None]):
    """The command for doing garbage collection for all workspaces."""

    async def _execute(
        self,
        context: JupiterBackgroundMutationContext,
        args: GCDoAllArgs,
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

        gc_service = GCService(
            time_provider=self._time_provider,
            domain_storage_engine=self._ports.domain_storage_engine,
        )

        LOGGER.info("gc_do_all starting workspace_count=%d", len(workspaces))
        processed = 0
        failed = 0

        for workspace in workspaces:
            LOGGER.info(
                "gc_do_all workspace ref_id=%s",
                workspace.ref_id.as_int(),
            )
            progress_reporter = self._progress_reporter_factory.new_reporter("nothing")
            user = users_by_id[users_id_by_workspace_id[workspace.ref_id]]
            gc_targets = infer_sync_targets_for_enabled_features(user, workspace, None)
            try:
                await gc_service.do_it(
                    context.domain_context,
                    progress_reporter,
                    user,
                    workspace,
                    gc_targets,
                )
                async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
                    await RemoveUnseenDevicesService().do_it(
                        context.domain_context, uow, user
                    )
                    await RemoveOldNotificationLogEntriesService().do_it(
                        context.domain_context, uow, user
                    )
            except Exception:
                failed += 1
                LOGGER.exception(
                    "gc_do_all failed for workspace ref_id=%s; "
                    "skipping and continuing with remaining workspaces",
                    workspace.ref_id,
                )
                continue
            processed += 1

        LOGGER.info(
            "gc_do_all finished workspace_count=%d processed=%d failed=%d",
            len(workspaces),
            processed,
            failed,
        )
