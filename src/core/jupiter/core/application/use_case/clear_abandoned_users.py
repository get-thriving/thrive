"""Background cleanup of users: abandoned sign-ups and closed accounts."""

import logging
from datetime import datetime, timedelta

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.sub.images.service.remove_owner_image_objects import (
    RemoveOwnerImageObjectsService,
)
from jupiter.core.common.sub.images.service.remove_owner_image_rows import (
    RemoveOwnerImageRowsService,
)
from jupiter.core.config import (
    JupiterBackgroundMutationContext,
    JupiterBackgroundMutationUseCase,
)
from jupiter.core.licensing.service.keep_instance_licenses import (
    KeepInstanceLicensesService,
)
from jupiter.core.user_workspace_link.user_workspace_link import UserWorkspaceLink
from jupiter.core.users.root import User
from jupiter.core.users.service.close_user_account import CloseUserAccountService
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.use_case import background_mutation_use_case
from jupiter.framework.use_case_io import UseCaseArgsBase, use_case_args
from jupiter.framework.utils.generic_destroyer import generic_destroyer

LOGGER = logging.getLogger(__name__)

# Users may still be in the post-signup workspace-creation flow; only remove older rows.
_ABANDONED_USER_MIN_AGE = timedelta(days=7)


# A closed account is checked for leftovers this long after it was closed, and
# then left alone: a store that has been down for a month is not coming back for
# this one.
_CLOSED_ACCOUNT_RETRY_WINDOW = timedelta(days=30)

# Who closes an account: the user, or an admin on their behalf. Other reasons,
# the garbage collector's for one, don't call for provider cleanup.
_CLOSED_ACCOUNT_REASONS = frozenset(
    {JupiterArchivalReason.USER, JupiterArchivalReason.ADMIN}
)


@use_case_args
class ClearAbandonedUsersArgs(UseCaseArgsBase):
    """Args for the clear-abandoned-users cron."""


@background_mutation_use_case("0 4 * * *")
class ClearAbandonedUsersUseCase(
    JupiterBackgroundMutationUseCase[ClearAbandonedUsersArgs, None]
):
    """Remove abandoned users, and finish closing accounts.

    A user with no workspace link is abandoned, and is removed along with all of
    their dependent entities.

    Closing an account does its cleanup after the commit: the Apple token is
    revoked and the pictures are removed. That can fail, or the process can die
    before it runs, and the account is closed all the same. So accounts closed
    recently get the cleanup again here. It does nothing for one that went
    through the first time.
    """

    async def _execute(
        self,
        context: JupiterBackgroundMutationContext,
        args: ClearAbandonedUsersArgs,
    ) -> None:
        """Execute the command's action."""
        async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
            users = await uow.get_for(User).find_all(allow_archived=True)
            user_workspace_links = await uow.get_for(UserWorkspaceLink).find_all(
                allow_archived=True
            )
            workspace_links_by_user = {
                link.user_ref_id: link for link in user_workspace_links
            }

        now = self._time_provider.get_current_time()

        LOGGER.info("clear_abandoned_users starting user_count=%d", len(users))
        removed = 0
        removed_ref_ids: set[EntityId] = set()

        for user in users:
            if user.ref_id in workspace_links_by_user:
                continue
            if now.the_ts - user.created_time.the_ts < _ABANDONED_USER_MIN_AGE:
                continue
            # The objects go first. The image rows are removed with the user, and
            # the store knows nothing of that, so a row has to outlive its object:
            # if the store is down, the user stays and is tried again tomorrow,
            # rather than leaving a picture nobody can find to remove.
            owner = EntityLink.std(User.__name__, user.ref_id)
            try:
                await RemoveOwnerImageObjectsService(
                    self._ports.domain_storage_engine, self._ports.image_store
                ).do_it(owner)
            except Exception:
                LOGGER.exception(
                    "clear_abandoned_users could not remove the images of user ref_id=%s",
                    user.ref_id,
                )
                continue
            try:
                async with self._ports.domain_storage_engine.get_unit_of_work() as uow:
                    await RemoveOwnerImageRowsService().do_it(
                        context.domain_context, uow, owner
                    )
                    # The first user to sign up holds the instance's license, and
                    # the others must not lose it with them.
                    await KeepInstanceLicensesService().do_it(
                        context.domain_context, uow, user.ref_id
                    )
                    await generic_destroyer(
                        context.domain_context, uow, User, user.ref_id
                    )
            except Exception:
                LOGGER.exception(
                    "clear_abandoned_users could not remove user ref_id=%s",
                    user.ref_id,
                )
                continue
            LOGGER.info("clear_abandoned_users removed user ref_id=%s", user.ref_id)
            removed += 1
            removed_ref_ids.add(user.ref_id)

        finished = 0
        for user in users:
            if user.ref_id in removed_ref_ids:
                continue
            if not self._is_recently_closed(user, now.the_ts):
                continue
            link = workspace_links_by_user.get(user.ref_id)
            if link is None:
                continue
            # One account failing must not keep the others from being finished.
            try:
                await CloseUserAccountService(self._ports).clean_up_after_commit(
                    context.domain_context, user, link.workspace_ref_id
                )
            except Exception:
                LOGGER.exception(
                    "clear_abandoned_users could not finish closing user ref_id=%s",
                    user.ref_id,
                )
                continue
            finished += 1

        LOGGER.info(
            "clear_abandoned_users finished user_count=%d removed=%d "
            "closed_finished=%d",
            len(users),
            removed,
            finished,
        )

    @staticmethod
    def _is_recently_closed(user: User, now: datetime) -> bool:
        """Whether the account was closed, by the user or an admin, in the window."""
        if not user.archived or user.archived_time is None:
            return False
        if user.get_archival_reason(JupiterArchivalReason) not in (
            _CLOSED_ACCOUNT_REASONS
        ):
            return False
        return now - user.archived_time.the_ts < _CLOSED_ACCOUNT_RETRY_WINDOW
