"""Decide whether there is something to nudge a user about."""

from typing import Final, assert_never

from jupiter.core.features import UserFeature, WorkspaceFeature
from jupiter.core.gamification.service.load_streak_pauses import (
    LoadStreakPausesService,
)
from jupiter.core.hosting import Hosting
from jupiter.core.licensing.service.resolve_access import ResolveAccessService
from jupiter.core.notifications.notification import Notification
from jupiter.core.notifications.notification_kind import NotificationKind
from jupiter.core.notifications.service.say_habits_of_the_day import (
    SayHabitsOfTheDayService,
)
from jupiter.core.notifications.service.say_streak_last_call import (
    SayStreakLastCallService,
)
from jupiter.core.user_workspace_link.user_workspace_link import (
    UserWorkspaceLinkRepository,
)
from jupiter.core.users.root import User
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.storage.repository import DomainUnitOfWork


class DecideNudgeService:
    """Decide whether there is something to nudge a user about, right now.

    Someone on vacation is left alone, and so is someone whose account is read-only,
    who couldn't do much about it.
    """

    _hosting: Final[Hosting]

    def __init__(self, hosting: Hosting) -> None:
        """Constructor."""
        self._hosting = hosting

    async def do_it(
        self,
        uow: DomainUnitOfWork,
        user: User,
        kind: NotificationKind,
        right_now: Timestamp,
    ) -> Notification | None:
        """The nudge of a kind, or None when there is nothing to say."""
        link = await uow.get(UserWorkspaceLinkRepository).load_by_user(user.ref_id)
        workspace = await uow.get_for(Workspace).load_by_id(link.workspace_ref_id)

        if kind == NotificationKind.HABITS_OF_THE_DAY:
            if not workspace.is_feature_available(WorkspaceFeature.HABITS):
                return None
        elif kind == NotificationKind.STREAK_LAST_CALL:
            if not user.is_feature_available(UserFeature.GAMIFICATION):
                return None
        else:
            assert_never(kind)

        access = await ResolveAccessService(self._hosting).do_it(uow, user, right_now)
        if access.is_read_only:
            return None

        today = user.local_date(right_now)
        pauses = await LoadStreakPausesService().do_it(
            uow, user, workspace, today, today
        )
        if pauses.is_vacation(today):
            return None

        if kind == NotificationKind.HABITS_OF_THE_DAY:
            return await SayHabitsOfTheDayService().do_it(
                uow, user, workspace, right_now
            )
        elif kind == NotificationKind.STREAK_LAST_CALL:
            return await SayStreakLastCallService().do_it(
                uow, user, workspace, right_now
            )
        else:
            assert_never(kind)
