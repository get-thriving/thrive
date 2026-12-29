"""PostgreSQL implementation of gamification task scores classes."""

from typing import Final, Mapping, cast

from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.gamification.impl.score_period_pk_storage import (
    db_encode_score_period_best_row,
    db_encode_score_stats_row,
    mapping_for_decode_score_period_best,
    mapping_for_decode_score_stats,
    optional_period_pk_match,
)
from jupiter.core.gamification.score_log import (
    ScoreLog,
    ScoreLogRepository,
)
from jupiter.core.gamification.score_log_entry import (
    ScoreLogEntry,
    ScoreLogEntryRepository,
)
from jupiter.core.gamification.score_period_best import (
    ScorePeriodBest,
    ScorePeriodBestRepository,
)
from jupiter.core.gamification.score_stats import ScoreStats, ScoreStatsRepository
from jupiter.core.gamification.streak_day import StreakDay, StreakDayRepository
from jupiter.core.gamification.streak_kind import StreakKind
from jupiter.core.gamification.streak_stats import (
    StreakStats,
    StreakStatsRepository,
)
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.realm.realm import RealmCodecRegistry, RealmThing
from jupiter.framework.storage.postgres.repository import (
    PostgresLeafEntityRepository,
    PostgresRecordRepository,
    PostgresTrunkEntityRepository,
)
from jupiter.framework.storage.postgres.row import RowType
from jupiter.framework.storage.repository import (
    RecordAlreadyExistsError,
    RecordNotFoundError,
)
from sqlalchemy import (
    Column,
    ColumnElement,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    and_,
    delete,
    insert,
    or_,
    select,
    update,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection


class PostgresScoreLogRepository(
    PostgresTrunkEntityRepository[ScoreLog], ScoreLogRepository
):
    """The score log repository."""

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
    ) -> None:
        """Constructor."""
        super().__init__(
            realm_codec_registry,
            connection,
            metadata,
            table_name="gamification_score_log",
        )


class PostgresScoreLogEntryRepository(
    PostgresLeafEntityRepository[ScoreLogEntry], ScoreLogEntryRepository
):
    """Postgres implementation of the score log entry repository."""

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
    ) -> None:
        """Constructor."""
        super().__init__(
            realm_codec_registry,
            connection,
            metadata,
            table_name="gamification_score_log_entry",
        )


class PostgresScoreStatsRepository(
    PostgresRecordRepository[
        ScoreStats, tuple[EntityId, RecurringTaskPeriod | None, str]
    ],
    ScoreStatsRepository,
):
    """Postgres implementation of the score stats repository."""

    _score_stats_table: Final[Table]

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
    ) -> None:
        """Constructor."""
        super().__init__(realm_codec_registry, connection, metadata)
        self._score_stats_table = Table(
            "gamification_score_stats",
            metadata,
            Column("created_time", DateTime(timezone=True), nullable=False),
            Column("last_modified_time", DateTime(timezone=True), nullable=False),
            Column(
                "score_log_ref_id",
                Integer,
                ForeignKey("gamification_score_log.ref_id"),
                nullable=False,
            ),
            Column("period", String, nullable=True),
            Column("timeline", String, nullable=False),
            Column("total_score", Integer, nullable=False),
            Column("inbox_task_cnt", Integer, nullable=False),
            Column("big_plan_cnt", Integer, nullable=False),
            keep_existing=True,
        )

    async def create(self, record: ScoreStats) -> ScoreStats:
        """Create a score stats."""
        try:
            await self._connection.execute(
                insert(self._score_stats_table).values(
                    **(
                        cast(
                            Mapping[str, RealmThing],
                            db_encode_score_stats_row(
                                self._realm_codec_registry, record
                            ),
                        )
                    ),
                ),
            )
        except IntegrityError as err:
            raise RecordAlreadyExistsError(
                f"Score stats for score log {record.score_log.ref_id}:{record.period}:{record.timeline} already exists",
            ) from err
        return record

    async def save(self, record: ScoreStats) -> ScoreStats:
        """Save a score stats."""
        result = await self._connection.execute(
            update(self._score_stats_table)
            .where(
                self._score_stats_table.c.score_log_ref_id == record.score_log.as_int()
            )
            .where(
                optional_period_pk_match(
                    self._score_stats_table.c.period, record.period
                )
            )
            .where(self._score_stats_table.c.timeline == record.timeline)
            .values(
                **(
                    cast(
                        Mapping[str, RealmThing],
                        db_encode_score_stats_row(self._realm_codec_registry, record),
                    )
                )
            ),
        )
        if result.rowcount == 0:
            raise RecordNotFoundError(
                f"The score stats {record.score_log.ref_id}:{record.period}:{record.timeline} does not exist"
            )
        return record

    async def remove(
        self, key: tuple[EntityId, RecurringTaskPeriod | None, str]
    ) -> None:
        """Remove a score stats."""
        result = await self._connection.execute(
            delete(self._score_stats_table)
            .where(self._score_stats_table.c.score_log_ref_id == key[0].as_int())
            .where(optional_period_pk_match(self._score_stats_table.c.period, key[1]))
            .where(self._score_stats_table.c.timeline == key[2])
        )
        if result.rowcount == 0:
            raise RecordNotFoundError(
                f"The score stats {key[0]}:{key[1]}:{key[2]} does not exist"
            )

    async def load_by_key_optional(
        self, key: tuple[EntityId, RecurringTaskPeriod | None, str]
    ) -> ScoreStats | None:
        """Load a score stats by it's unique key."""
        result = (
            await self._connection.execute(
                select(self._score_stats_table)
                .where(self._score_stats_table.c.score_log_ref_id == key[0].as_int())
                .where(
                    optional_period_pk_match(self._score_stats_table.c.period, key[1])
                )
                .where(self._score_stats_table.c.timeline == key[2])
            )
        ).first()
        if result is None:
            return None
        return self._row_to_entity(result)

    async def find_all(self, prefix: EntityId | list[EntityId]) -> list[ScoreStats]:
        """Find all score stats for a score log."""
        result = await self._connection.execute(
            select(self._score_stats_table).where(
                self._score_stats_table.c.score_log_ref_id.in_(
                    [prefix.as_int()]
                    if isinstance(prefix, EntityId)
                    else [p.as_int() for p in prefix]
                )
            )
        )
        return [self._row_to_entity(row) for row in result]

    async def find_all_in_timerange(
        self,
        score_log_ref_id: EntityId,
        period: RecurringTaskPeriod,
        start_date: ADate,
        end_date: ADate,
    ) -> list[ScoreStats]:
        """Find all score stats in a given time range."""
        result = await self._connection.execute(
            select(self._score_stats_table)
            .where(
                self._score_stats_table.c.score_log_ref_id == score_log_ref_id.as_int()
            )
            .where(self._score_stats_table.c.period == period.value)
            .where(
                self._score_stats_table.c.created_time
                >= self._realm_codec_registry.db_encode(start_date)
            )
            .where(
                self._score_stats_table.c.created_time
                <= self._realm_codec_registry.db_encode(
                    end_date.to_timestamp_at_end_of_day()
                )
            )
        )

        return [self._row_to_entity(row) for row in result]

    async def find_all_for_keys(
        self, keys: list[tuple[EntityId, RecurringTaskPeriod | None, str]]
    ) -> list[ScoreStats]:
        """Find all score stats matching the given natural keys, in one query."""
        if not keys:
            return []
        conditions = [
            and_(
                self._score_stats_table.c.score_log_ref_id == score_log_ref_id.as_int(),
                optional_period_pk_match(self._score_stats_table.c.period, period),
                self._score_stats_table.c.timeline == timeline,
            )
            for score_log_ref_id, period, timeline in keys
        ]
        result = await self._connection.execute(
            select(self._score_stats_table).where(or_(*conditions))
        )
        return [self._row_to_entity(row) for row in result]

    async def upsert_all(self, records: list[ScoreStats]) -> None:
        """Upsert a batch of score stats in a single statement."""
        if not records:
            return
        rows = [
            db_encode_score_stats_row(self._realm_codec_registry, record)
            for record in records
        ]
        insert_stmt = pg_insert(self._score_stats_table).values(rows)
        upsert_stmt = insert_stmt.on_conflict_do_update(
            index_elements=["score_log_ref_id", "period", "timeline"],
            set_={
                "total_score": insert_stmt.excluded.total_score,
                "inbox_task_cnt": insert_stmt.excluded.inbox_task_cnt,
                "big_plan_cnt": insert_stmt.excluded.big_plan_cnt,
                "last_modified_time": insert_stmt.excluded.last_modified_time,
            },
        )
        await self._connection.execute(upsert_stmt)

    def _row_to_entity(self, row: RowType) -> ScoreStats:
        return self._realm_codec_registry.db_decode(
            ScoreStats,
            cast(
                Mapping[str, RealmThing],
                mapping_for_decode_score_stats(row._mapping),
            ),
        )


class PostgresScorePeriodBestRepository(
    PostgresRecordRepository[
        ScorePeriodBest,
        tuple[EntityId, RecurringTaskPeriod | None, str, RecurringTaskPeriod],
    ],
    ScorePeriodBestRepository,
):
    """Postgres implementation of the score period best repository."""

    _score_period_best_table: Final[Table]

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
    ) -> None:
        """Constructor."""
        super().__init__(realm_codec_registry, connection, metadata)
        self._score_period_best_table = Table(
            "gamification_score_period_best",
            metadata,
            Column("created_time", DateTime(timezone=True), nullable=False),
            Column("last_modified_time", DateTime(timezone=True), nullable=False),
            Column(
                "score_log_ref_id",
                Integer,
                ForeignKey("gamification_score_log.ref_id"),
                nullable=False,
            ),
            Column("period", String, nullable=True),
            Column("timeline", String, nullable=False),
            Column("sub_period", String, nullable=False),
            Column("total_score", Integer, nullable=False),
            Column("inbox_task_cnt", Integer, nullable=False),
            Column("big_plan_cnt", Integer, nullable=False),
            keep_existing=True,
        )

    async def create(self, record: ScorePeriodBest) -> ScorePeriodBest:
        """Create a score period best."""
        try:
            await self._connection.execute(
                insert(self._score_period_best_table).values(
                    **(
                        cast(
                            Mapping[str, RealmThing],
                            db_encode_score_period_best_row(
                                self._realm_codec_registry, record
                            ),
                        )
                    ),
                ),
            )
        except IntegrityError as err:
            raise RecordAlreadyExistsError(
                f"Score period best for score log {record.score_log}:{record.period}:{record.timeline}:{record.sub_period} already exists",
            ) from err
        return record

    async def save(self, record: ScorePeriodBest) -> ScorePeriodBest:
        """Save a score period best."""
        result = await self._connection.execute(
            update(self._score_period_best_table)
            .where(
                self._score_period_best_table.c.score_log_ref_id
                == record.score_log.as_int()
            )
            .where(
                optional_period_pk_match(
                    self._score_period_best_table.c.period, record.period
                )
            )
            .where(self._score_period_best_table.c.timeline == record.timeline)
            .where(
                self._score_period_best_table.c.sub_period == record.sub_period.value
            )
            .values(
                **(
                    cast(
                        Mapping[str, RealmThing],
                        db_encode_score_period_best_row(
                            self._realm_codec_registry, record
                        ),
                    )
                ),
            ),
        )
        if result.rowcount == 0:
            raise RecordNotFoundError(
                f"The score period best {record.score_log}:{record.period}:{record.timeline}:{record.sub_period} does not exist"
            )
        return record

    async def remove(
        self, key: tuple[EntityId, RecurringTaskPeriod | None, str, RecurringTaskPeriod]
    ) -> None:
        """Remove a score period best."""
        result = await self._connection.execute(
            delete(self._score_period_best_table)
            .where(self._score_period_best_table.c.score_log_ref_id == key[0].as_int())
            .where(
                optional_period_pk_match(self._score_period_best_table.c.period, key[1])
            )
            .where(self._score_period_best_table.c.timeline == key[2])
            .where(self._score_period_best_table.c.sub_period == key[3].value)
        )
        if result.rowcount == 0:
            raise RecordNotFoundError(
                f"The score period best {key[0]}:{key[1]}:{key[2]}:{key[3]} does not exist"
            )

    async def load_by_key_optional(
        self, key: tuple[EntityId, RecurringTaskPeriod | None, str, RecurringTaskPeriod]
    ) -> ScorePeriodBest | None:
        """Load a score period best by it's unique key."""
        result = (
            await self._connection.execute(
                select(self._score_period_best_table)
                .where(
                    self._score_period_best_table.c.score_log_ref_id == key[0].as_int()
                )
                .where(
                    optional_period_pk_match(
                        self._score_period_best_table.c.period, key[1]
                    )
                )
                .where(self._score_period_best_table.c.timeline == key[2])
                .where(self._score_period_best_table.c.sub_period == key[3].value)
            )
        ).first()
        if result is None:
            return None
        return self._row_to_entity(result)

    async def find_all(
        self, prefix: EntityId | list[EntityId]
    ) -> list[ScorePeriodBest]:
        """Find all score period best for a score log."""
        result = await self._connection.execute(
            select(self._score_period_best_table).where(
                self._score_period_best_table.c.score_log_ref_id.in_(
                    [prefix.as_int()]
                    if isinstance(prefix, EntityId)
                    else [p.as_int() for p in prefix]
                )
            )
        )
        return [self._row_to_entity(row) for row in result]

    async def find_all_for_keys(
        self,
        keys: list[
            tuple[EntityId, RecurringTaskPeriod | None, str, RecurringTaskPeriod]
        ],
    ) -> list[ScorePeriodBest]:
        """Find all score period bests matching the given natural keys, in one query."""
        if not keys:
            return []
        conditions = [
            and_(
                self._score_period_best_table.c.score_log_ref_id
                == score_log_ref_id.as_int(),
                optional_period_pk_match(
                    self._score_period_best_table.c.period, period
                ),
                self._score_period_best_table.c.timeline == timeline,
                self._score_period_best_table.c.sub_period == sub_period.value,
            )
            for score_log_ref_id, period, timeline, sub_period in keys
        ]
        result = await self._connection.execute(
            select(self._score_period_best_table).where(or_(*conditions))
        )
        return [self._row_to_entity(row) for row in result]

    async def upsert_all(self, records: list[ScorePeriodBest]) -> None:
        """Upsert a batch of score period bests in a single statement."""
        if not records:
            return
        rows = [
            db_encode_score_period_best_row(self._realm_codec_registry, record)
            for record in records
        ]
        insert_stmt = pg_insert(self._score_period_best_table).values(rows)
        upsert_stmt = insert_stmt.on_conflict_do_update(
            index_elements=["score_log_ref_id", "period", "timeline", "sub_period"],
            set_={
                "total_score": insert_stmt.excluded.total_score,
                "inbox_task_cnt": insert_stmt.excluded.inbox_task_cnt,
                "big_plan_cnt": insert_stmt.excluded.big_plan_cnt,
                "last_modified_time": insert_stmt.excluded.last_modified_time,
            },
        )
        await self._connection.execute(upsert_stmt)

    def _row_to_entity(self, row: RowType) -> ScorePeriodBest:
        return self._realm_codec_registry.db_decode(
            ScorePeriodBest,
            cast(
                Mapping[str, RealmThing],
                mapping_for_decode_score_period_best(row._mapping),
            ),
        )


class PostgresStreakDayRepository(
    PostgresRecordRepository[StreakDay, tuple[EntityId, ADate]],
    StreakDayRepository,
):
    """Postgres implementation of the streak day repository."""

    _streak_day_table: Final[Table]

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
    ) -> None:
        """Constructor."""
        super().__init__(realm_codec_registry, connection, metadata)
        self._streak_day_table = Table(
            "gamification_streak_day",
            metadata,
            Column("created_time", DateTime(timezone=True), nullable=False),
            Column("last_modified_time", DateTime(timezone=True), nullable=False),
            Column(
                "score_log_ref_id",
                Integer,
                ForeignKey("gamification_score_log.ref_id"),
                primary_key=True,
            ),
            Column("date", Date, primary_key=True),
            Column("inbox_task_ref_ids", JSONB, nullable=False),
            Column("habit_inbox_task_ref_ids", JSONB, nullable=False),
            keep_existing=True,
        )

    async def create(self, record: StreakDay) -> StreakDay:
        """Create a streak day."""
        try:
            await self._connection.execute(
                insert(self._streak_day_table).values(**self._to_row(record))
            )
        except IntegrityError as err:
            raise RecordAlreadyExistsError(
                f"Streak day for score log {record.score_log}:{record.date} already exists",
            ) from err
        return record

    async def save(self, record: StreakDay) -> StreakDay:
        """Save a streak day."""
        result = await self._connection.execute(
            update(self._streak_day_table)
            .where(self._has_key(record.key))
            .values(**self._to_row(record))
        )
        if result.rowcount == 0:
            raise RecordNotFoundError(
                f"Streak day for score log {record.score_log}:{record.date} does not exist"
            )
        return record

    async def remove(self, key: tuple[EntityId, ADate]) -> None:
        """Remove a streak day."""
        result = await self._connection.execute(
            delete(self._streak_day_table).where(self._has_key(key))
        )
        if result.rowcount == 0:
            raise RecordNotFoundError(
                f"Streak day for score log {key[0]}:{key[1]} does not exist"
            )

    async def load_by_key_optional(
        self, key: tuple[EntityId, ADate]
    ) -> StreakDay | None:
        """Load a streak day by its key."""
        result = await self._connection.execute(
            select(self._streak_day_table).where(self._has_key(key))
        )
        row = result.first()
        return self._row_to_entity(row) if row is not None else None

    async def find_all(self, prefix: EntityId | list[EntityId]) -> list[StreakDay]:
        """Find all the streak days of a score log, or of several."""
        prefixes = prefix if isinstance(prefix, list) else [prefix]
        result = await self._connection.execute(
            select(self._streak_day_table).where(
                self._streak_day_table.c.score_log_ref_id.in_(
                    [ref_id.as_int() for ref_id in prefixes]
                )
            )
        )
        return [self._row_to_entity(row) for row in result]

    async def find_all_between_dates(
        self, score_log_ref_id: EntityId, start_date: ADate, end_date: ADate
    ) -> list[StreakDay]:
        """Find the days between two dates, both included, oldest first."""
        result = await self._connection.execute(
            select(self._streak_day_table)
            .where(
                self._streak_day_table.c.score_log_ref_id == score_log_ref_id.as_int()
            )
            .where(
                self._streak_day_table.c.date
                >= self._realm_codec_registry.db_encode(start_date)
            )
            .where(
                self._streak_day_table.c.date
                <= self._realm_codec_registry.db_encode(end_date)
            )
            .order_by(self._streak_day_table.c.date)
        )
        return [self._row_to_entity(row) for row in result]

    async def upsert_all(self, records: list[StreakDay]) -> None:
        """Upsert a batch of streak days in a single statement."""
        if not records:
            return
        insert_stmt = pg_insert(self._streak_day_table).values(
            [self._to_row(record) for record in records]
        )
        await self._connection.execute(
            insert_stmt.on_conflict_do_update(
                index_elements=["score_log_ref_id", "date"],
                set_={
                    "inbox_task_ref_ids": insert_stmt.excluded.inbox_task_ref_ids,
                    "habit_inbox_task_ref_ids": insert_stmt.excluded.habit_inbox_task_ref_ids,
                    "last_modified_time": insert_stmt.excluded.last_modified_time,
                },
            )
        )

    def _has_key(self, key: tuple[EntityId, ADate]) -> ColumnElement[bool]:
        return and_(
            self._streak_day_table.c.score_log_ref_id == key[0].as_int(),
            self._streak_day_table.c.date
            == self._realm_codec_registry.db_encode(key[1]),
        )

    def _to_row(self, record: StreakDay) -> Mapping[str, RealmThing]:
        return cast(
            Mapping[str, RealmThing], self._realm_codec_registry.db_encode(record)
        )

    def _row_to_entity(self, row: RowType) -> StreakDay:
        return self._realm_codec_registry.db_decode(
            StreakDay, cast(Mapping[str, RealmThing], row._mapping)
        )


class PostgresStreakStatsRepository(
    PostgresRecordRepository[StreakStats, tuple[EntityId, StreakKind]],
    StreakStatsRepository,
):
    """Postgres implementation of the streak stats repository."""

    _streak_stats_table: Final[Table]

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
    ) -> None:
        """Constructor."""
        super().__init__(realm_codec_registry, connection, metadata)
        self._streak_stats_table = Table(
            "gamification_streak_stats",
            metadata,
            Column("created_time", DateTime(timezone=True), nullable=False),
            Column("last_modified_time", DateTime(timezone=True), nullable=False),
            Column(
                "score_log_ref_id",
                Integer,
                ForeignKey("gamification_score_log.ref_id"),
                primary_key=True,
            ),
            Column("kind", String, primary_key=True),
            Column("last_run", JSONB(none_as_null=True), nullable=True),
            Column("best_run", JSONB(none_as_null=True), nullable=True),
            keep_existing=True,
        )

    async def create(self, record: StreakStats) -> StreakStats:
        """Create the stats of a streak."""
        try:
            await self._connection.execute(
                insert(self._streak_stats_table).values(**self._to_row(record))
            )
        except IntegrityError as err:
            raise RecordAlreadyExistsError(
                f"Streak stats for score log {record.score_log}:{record.kind} already exist",
            ) from err
        return record

    async def save(self, record: StreakStats) -> StreakStats:
        """Save the stats of a streak."""
        result = await self._connection.execute(
            update(self._streak_stats_table)
            .where(self._has_key(record.key))
            .values(**self._to_row(record))
        )
        if result.rowcount == 0:
            raise RecordNotFoundError(
                f"Streak stats for score log {record.score_log}:{record.kind} do not exist"
            )
        return record

    async def remove(self, key: tuple[EntityId, StreakKind]) -> None:
        """Remove the stats of a streak."""
        result = await self._connection.execute(
            delete(self._streak_stats_table).where(self._has_key(key))
        )
        if result.rowcount == 0:
            raise RecordNotFoundError(
                f"Streak stats for score log {key[0]}:{key[1]} do not exist"
            )

    async def load_by_key_optional(
        self, key: tuple[EntityId, StreakKind]
    ) -> StreakStats | None:
        """Load the stats of a streak by their key."""
        result = await self._connection.execute(
            select(self._streak_stats_table).where(self._has_key(key))
        )
        row = result.first()
        return self._row_to_entity(row) if row is not None else None

    async def find_all(self, prefix: EntityId | list[EntityId]) -> list[StreakStats]:
        """Find all the streak stats of a score log, or of several."""
        prefixes = prefix if isinstance(prefix, list) else [prefix]
        result = await self._connection.execute(
            select(self._streak_stats_table).where(
                self._streak_stats_table.c.score_log_ref_id.in_(
                    [ref_id.as_int() for ref_id in prefixes]
                )
            )
        )
        return [self._row_to_entity(row) for row in result]

    async def upsert_all(self, records: list[StreakStats]) -> None:
        """Upsert a batch of streak stats in a single statement."""
        if not records:
            return
        insert_stmt = pg_insert(self._streak_stats_table).values(
            [self._to_row(record) for record in records]
        )
        await self._connection.execute(
            insert_stmt.on_conflict_do_update(
                index_elements=["score_log_ref_id", "kind"],
                set_={
                    "last_run": insert_stmt.excluded.last_run,
                    "best_run": insert_stmt.excluded.best_run,
                    "last_modified_time": insert_stmt.excluded.last_modified_time,
                },
            )
        )

    def _has_key(self, key: tuple[EntityId, StreakKind]) -> ColumnElement[bool]:
        return and_(
            self._streak_stats_table.c.score_log_ref_id == key[0].as_int(),
            self._streak_stats_table.c.kind == key[1].value,
        )

    def _to_row(self, record: StreakStats) -> Mapping[str, RealmThing]:
        return cast(
            Mapping[str, RealmThing], self._realm_codec_registry.db_encode(record)
        )

    def _row_to_entity(self, row: RowType) -> StreakStats:
        return self._realm_codec_registry.db_decode(
            StreakStats, cast(Mapping[str, RealmThing], row._mapping)
        )
