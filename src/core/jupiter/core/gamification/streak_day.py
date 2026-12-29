"""The inbox tasks a user marked done on a day."""

import abc

from jupiter.core.common.sub.inbox_tasks.root import InboxTask
from jupiter.core.gamification.streak_kind import StreakKind
from jupiter.core.named_entity_tag import NamedEntityTag
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import ParentLink
from jupiter.framework.record import (
    Record,
    create_record_action,
    record,
    update_record_action,
)
from jupiter.framework.storage.repository import RecordRepository


@record("ScoreLog")
class StreakDay(Record):
    """The inbox tasks a user marked done on a day, in their time zone.

    It keeps the tasks, and not just that there were some, so that reopening one
    of two leaves the day counted.
    """

    score_log: ParentLink
    date: ADate
    inbox_task_ref_ids: list[EntityId]
    # Those of the above that are of a habit.
    habit_inbox_task_ref_ids: list[EntityId]

    @staticmethod
    @create_record_action
    def new_streak_day(
        ctx: DomainContext, score_log_ref_id: EntityId, date: ADate
    ) -> "StreakDay":
        """Create a day with nothing done on it."""
        return StreakDay._create(
            ctx,
            score_log=ParentLink(score_log_ref_id),
            date=date,
            inbox_task_ref_ids=[],
            habit_inbox_task_ref_ids=[],
        )

    @update_record_action
    def add_task(self, ctx: DomainContext, inbox_task: InboxTask) -> "StreakDay":
        """Count a task as done on the day."""
        if inbox_task.ref_id in self.inbox_task_ref_ids:
            return self
        is_of_habit = inbox_task.owner.the_type == NamedEntityTag.HABIT.value
        return self._new_version(
            ctx,
            inbox_task_ref_ids=[*self.inbox_task_ref_ids, inbox_task.ref_id],
            habit_inbox_task_ref_ids=[
                *self.habit_inbox_task_ref_ids,
                *([inbox_task.ref_id] if is_of_habit else []),
            ],
        )

    @update_record_action
    def remove_task(self, ctx: DomainContext, inbox_task: InboxTask) -> "StreakDay":
        """No longer count a task as done on the day."""
        return self._new_version(
            ctx,
            inbox_task_ref_ids=[
                ref_id
                for ref_id in self.inbox_task_ref_ids
                if ref_id != inbox_task.ref_id
            ],
            habit_inbox_task_ref_ids=[
                ref_id
                for ref_id in self.habit_inbox_task_ref_ids
                if ref_id != inbox_task.ref_id
            ],
        )

    def counts_for(self, kind: StreakKind) -> bool:
        """Whether the day counts in a streak."""
        if kind == StreakKind.ANY_TASK:
            return len(self.inbox_task_ref_ids) > 0
        else:  # kind == StreakKind.ANY_HABIT
            return len(self.habit_inbox_task_ref_ids) > 0

    @property
    def raw_key(self) -> object:
        """The raw key of the streak day."""
        return self.key

    @property
    def key(self) -> tuple[EntityId, ADate]:
        """The key of the streak day."""
        return self.score_log.ref_id, self.date


class StreakDayRepository(RecordRepository[StreakDay, tuple[EntityId, ADate]], abc.ABC):
    """A repository of streak days."""

    @abc.abstractmethod
    async def find_all_between_dates(
        self, score_log_ref_id: EntityId, start_date: ADate, end_date: ADate
    ) -> list[StreakDay]:
        """Find the days between two dates, both included, oldest first."""

    @abc.abstractmethod
    async def upsert_all(self, records: list[StreakDay]) -> None:
        """Upsert a batch of streak days in a single statement."""
