"""Statistics about a streak."""

import abc

from jupiter.core.common.streak_run import StreakRun
from jupiter.core.gamification.streak_kind import StreakKind
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import ParentLink
from jupiter.framework.record import (
    Record,
    create_record_action,
    record,
)
from jupiter.framework.storage.repository import RecordRepository


@record("ScoreLog")
class StreakStats(Record):
    """Statistics about a streak, worked out from the days it is made of.

    Whether the last run still goes on is not kept here, as it changes with the
    days that go by, and not just with what is done.
    """

    score_log: ParentLink
    kind: StreakKind
    last_run: StreakRun | None
    best_run: StreakRun | None

    @staticmethod
    @create_record_action
    def new_streak_stats(
        ctx: DomainContext,
        score_log_ref_id: EntityId,
        kind: StreakKind,
        runs: list[StreakRun],
    ) -> "StreakStats":
        """Create the stats of a streak from all its runs, oldest first."""
        return StreakStats._create(
            ctx,
            score_log=ParentLink(score_log_ref_id),
            kind=kind,
            last_run=runs[-1] if runs else None,
            best_run=StreakRun.find_best(runs),
        )

    @property
    def raw_key(self) -> object:
        """The raw key of the streak stats."""
        return self.key

    @property
    def key(self) -> tuple[EntityId, StreakKind]:
        """The key of the streak stats."""
        return self.score_log.ref_id, self.kind


class StreakStatsRepository(
    RecordRepository[StreakStats, tuple[EntityId, StreakKind]], abc.ABC
):
    """A repository of streak stats."""

    @abc.abstractmethod
    async def upsert_all(self, records: list[StreakStats]) -> None:
        """Upsert a batch of streak stats in a single statement."""
