"""Close a user's account and workspace."""

import logging

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.auth.service.urgent_clear_auth_info_for_user import (
    UrgentClearAuthInfoForUser,
)
from jupiter.core.commerce.service.cancel_user_subscriptions import (
    CancelUserSubscriptionsService,
)
from jupiter.core.common.sub.images.service.remove_owner_image_objects import (
    RemoveOwnerImageObjectsService,
)
from jupiter.core.config import JupiterPorts
from jupiter.core.user_workspace_link.user_workspace_link import (
    UserWorkspaceLink,
    UserWorkspaceLinkRepository,
)
from jupiter.core.users.root import User
from jupiter.core.users.sub.device.root import Device
from jupiter.core.users.sub.device.service.remove import RemoveDeviceService
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.context import DomainContext
from jupiter.framework.storage.repository import DomainUnitOfWork
from jupiter.framework.utils.generic_full_archiver import generic_full_archiver

LOGGER = logging.getLogger(__name__)


class CloseUserAccountService:
    """Close a user's account, for the user or on their behalf.

    Closing is done in two steps. The first is meant to run in a transaction,
    and archives the user, their workspace link and their workspace, and removes
    the devices they used. The second
    runs after the commit, and clears provider auth, removes the pictures and
    cancels what the user pays for.
    """

    def __init__(self, ports: JupiterPorts) -> None:
        """Constructor."""
        self._ports = ports

    async def archive_in_transaction(
        self,
        ctx: DomainContext,
        uow: DomainUnitOfWork,
        user: User,
        reason: JupiterArchivalReason,
    ) -> EntityId:
        """Archive the user and their workspace. Gives the workspace's ref id."""
        user_workspace_link = await uow.get(UserWorkspaceLinkRepository).load_by_user(
            user.ref_id
        )
        if not user_workspace_link.archived:
            await uow.get_for(UserWorkspaceLink).save(
                user_workspace_link.mark_archived(ctx, reason)
            )

        await generic_full_archiver(
            ctx, uow, Workspace, user_workspace_link.workspace_ref_id, reason
        )
        # What the user opened Thrive on is nobody's business anymore, so it does not
        # stay with the archived rows.
        for device in await uow.get_for(Device).find_all(
            parent_ref_id=user.ref_id, allow_archived=True
        ):
            await RemoveDeviceService().do_it(ctx, uow, device)
        await generic_full_archiver(ctx, uow, User, user.ref_id, reason)

        return user_workspace_link.workspace_ref_id

    async def clean_up_after_commit(
        self, ctx: DomainContext, user: User, workspace_ref_id: EntityId
    ) -> None:
        """Clear provider auth credentials, remove the pictures, and stop the billing."""
        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            await UrgentClearAuthInfoForUser(self._ports.apple_oauth_client).do_it(
                uow, ctx, user
            )

        # An archived account keeps its rows, but not a picture anyone can still
        # fetch. The account is closed either way, whatever the store says.
        try:
            remove_image_objects = RemoveOwnerImageObjectsService(
                self._ports.domain_storage_engine, self._ports.image_store
            )
            await remove_image_objects.do_it(EntityLink.std(User.__name__, user.ref_id))
            await remove_image_objects.do_it(
                EntityLink.std(Workspace.__name__, workspace_ref_id)
            )
        except Exception:
            LOGGER.exception(
                "close_user_account could not remove the images of user ref_id=%s",
                user.ref_id,
            )

        # Closing the account has to stop the billing, but it is done either way,
        # whatever Stripe says. A failure is tried again with the rest of this
        # clean-up, daily, by clear-abandoned-users.
        try:
            await CancelUserSubscriptionsService(
                self._ports.domain_storage_engine, self._ports.stripe_client
            ).do_it(user.ref_id)
        except Exception:
            LOGGER.exception(
                "close_user_account could not cancel the subscriptions of user ref_id=%s",
                user.ref_id,
            )
