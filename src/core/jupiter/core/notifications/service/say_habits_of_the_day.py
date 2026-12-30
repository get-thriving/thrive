"""What to say about the habits of the day."""

from typing import Final

from jupiter.core.apps.habits.collection import HabitCollection
from jupiter.core.apps.habits.sub.habit.root import Habit
from jupiter.core.apps.habits.sub.streak_inactive_period.root import (
    HabitStreakInactivePeriodRepository,
)
from jupiter.core.common.sub.inbox_tasks.root import InboxTaskRepository
from jupiter.core.common.sub.inbox_tasks.status import InboxTaskStatus
from jupiter.core.common.url_path import UrlPath
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.core.notifications.notification import Notification
from jupiter.core.users.root import User
from jupiter.core.users.sub.device.root import Device
from jupiter.core.workspaces.root import Workspace
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.storage.repository import DomainUnitOfWork

# Someone who hasn't opened Thrive for longer than this has left, or is taking a break.
_SEEN_WITHIN_DAYS: Final[int] = 7

# A phone cuts a long text anyway, and a push can only hold so much.
_NAMES_SHOWN: Final[int] = 4
_NAME_LENGTH: Final[int] = 40

_PATH: Final[UrlPath] = UrlPath("/app/workspace/core/inbox-tasks")


class SayHabitsOfTheDayService:
    """Say which habits are left to do today, if there are any."""

    async def do_it(
        self,
        uow: DomainUnitOfWork,
        user: User,
        workspace: Workspace,
        right_now: Timestamp,
    ) -> Notification | None:
        """The nudge, or None when there is nothing to say."""
        today = user.local_date(right_now)
        if not await self._is_still_around(uow, user, today):
            return None
        names = [h.name for h in await self._left_to_do(uow, workspace, today)]
        if len(names) == 0:
            return None
        return Notification(
            title=(
                "1 habit left today"
                if len(names) == 1
                else f"{len(names)} habits left today"
            ),
            text=_list_of([_shortened(str(name)) for name in names]),
            path=_PATH,
            expires_at=user.end_of_local_day(right_now),
        )

    @staticmethod
    async def _is_still_around(uow: DomainUnitOfWork, user: User, today: ADate) -> bool:
        oldest = today.subtract_days(_SEEN_WITHIN_DAYS)
        devices = await uow.get_for(Device).find_all(parent_ref_id=user.ref_id)
        return any(device.last_seen_on >= oldest for device in devices)

    @staticmethod
    async def _left_to_do(
        uow: DomainUnitOfWork, workspace: Workspace, today: ADate
    ) -> list[Habit]:
        """The habits with a task due today that nobody has done or given up on."""
        collection = await uow.get_for(HabitCollection).load_by_parent(workspace.ref_id)
        habits = [
            habit
            for habit in await uow.get_for(Habit).find_all(collection.ref_id)
            if not habit.suspended
        ]
        inactive = {
            period.habit.ref_id
            for period in await uow.get(
                HabitStreakInactivePeriodRepository
            ).find_all_for_habits_overlapping([h.ref_id for h in habits], today, today)
        }
        open_tasks = await uow.get(InboxTaskRepository).find_all_for_owner_created_desc(
            owner=[
                EntityLink.std(NamedEntityTag.HABIT.value, h.ref_id) for h in habits
            ],
            filter_status=InboxTaskStatus.all_workable_statuses(),
        )
        # A task of before that is still open is of a day that is over.
        due_today = {task.owner.ref_id for task in open_tasks if task.due_date == today}
        return [h for h in habits if h.ref_id in due_today - inactive]


def _shortened(name: str) -> str:
    return name if len(name) <= _NAME_LENGTH else f"{name[: _NAME_LENGTH - 1]}…"


def _list_of(names: list[str]) -> str:
    more = len(names) - _NAMES_SHOWN
    if more <= 0:
        return ", ".join(names)
    return f"{', '.join(names[:_NAMES_SHOWN])} and {more} more"
