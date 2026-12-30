"""Shared service for finding what day it is in a workspace."""

from jupiter.core.user_workspace_link.user_workspace_link import (
    UserWorkspaceLinkRepository,
)
from jupiter.core.users.root import User
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.storage.repository import DomainUnitOfWork


class LoadWorkspaceTodayService:
    """Shared service for finding what day it is in a workspace.

    It is the day of the user the workspace belongs to, in their time zone.
    Someone who works on an entity shared with them may be on another day, but
    what is made for the entity goes by its owner's, as the generation that runs
    by itself does.
    """

    async def do_it(
        self, uow: DomainUnitOfWork, workspace_ref_id: EntityId, right_now: Timestamp
    ) -> ADate:
        """Find the day it is in a workspace at a moment."""
        link = await uow.get(UserWorkspaceLinkRepository).load_by_workspace(
            workspace_ref_id
        )
        user = await uow.get_for(User).load_by_id(link.user_ref_id)
        return user.local_date(right_now)
