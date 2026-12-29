"""The PostgreSQL repository for habits."""

from typing import Final, Mapping, cast

from jupiter.core.apps.habits.streak_mark import (
    HabitStreakMark,
    HabitStreakMarkRepository,
)
from jupiter.core.apps.habits.sub.streak_inactive_period.root import (
    HabitStreakInactivePeriod,
    HabitStreakInactivePeriodRepository,
)
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.realm.realm import RealmCodecRegistry, RealmThing
from jupiter.framework.storage.postgres.repository import (
    PostgresLeafEntityRepository,
    PostgresRecordRepository,
)
from jupiter.framework.storage.postgres.row import RowType
from jupiter.framework.storage.repository import (
    RecordAlreadyExistsError,
    RecordNotFoundError,
)
from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    Table,
    column,
    delete,
    exists,
    insert,
    select,
    table,
    update,
)
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncConnection


class PostgresHabitStreakMarkRepository(
    PostgresRecordRepository[HabitStreakMark, tuple[EntityId, ADate]],
    HabitStreakMarkRepository,
):
    """The PostgreSQL repository for habit streak marks."""

    _habit_streak_mark_table: Final[Table]

    def __init__(
        self,
        realm_codec_registry: RealmCodecRegistry,
        connection: AsyncConnection,
        metadata: MetaData,
    ) -> None:
        """Constructor."""
        super().__init__(realm_codec_registry, connection, metadata)
        self._habit_streak_mark_table = Table(
            "habit_streak_marks",
            metadata,
            Column("habit_ref_id", Integer, ForeignKey("habit.ref_id"), nullable=False),
            Column("date", Date, nullable=False),
            Column("statuses", JSON, nullable=False),
            Column("created_time", DateTime(timezone=True), nullable=False),
            Column("last_modified_time", DateTime(timezone=True), nullable=False),
            keep_existing=True,
        )

    async def create(self, record: HabitStreakMark) -> HabitStreakMark:
        """Create a new habit streak mark."""
        try:
            await self._connection.execute(
                insert(self._habit_streak_mark_table).values(
                    **(
                        cast(
                            Mapping[str, RealmThing],
                            self._realm_codec_registry.db_encode(record),
                        )
                    ),
                ),
            )
        except IntegrityError as err:
            raise RecordAlreadyExistsError(
                f"Habit streak mark for habit {record.habit.ref_id} already exists",
            ) from err
        return record

    async def save(self, record: HabitStreakMark) -> HabitStreakMark:
        """Save a habit streak mark."""
        result = await self._connection.execute(
            update(self._habit_streak_mark_table)
            .where(
                self._habit_streak_mark_table.c.habit_ref_id == record.habit.as_int()
            )
            .where(
                self._habit_streak_mark_table.c.date
                == self._realm_codec_registry.db_encode(record.date)
            )
            .values(
                **(
                    cast(
                        Mapping[str, RealmThing],
                        self._realm_codec_registry.db_encode(record),
                    )
                ),
            )
        )
        if result.rowcount == 0:
            raise RecordNotFoundError(
                f"Habit streak mark for habit {record.habit.ref_id} on {record.date} not found",
            )
        return record

    async def remove(self, key: tuple[EntityId, ADate]) -> None:
        """Remove a habit streak mark."""
        result = await self._connection.execute(
            delete(self._habit_streak_mark_table)
            .where(self._habit_streak_mark_table.c.habit_ref_id == key[0].as_int())
            .where(
                self._habit_streak_mark_table.c.date
                == self._realm_codec_registry.db_encode(key[1])
            )
        )
        if result.rowcount == 0:
            raise RecordNotFoundError(
                f"Habit streak mark for habit {key[0]} on {key[1]} not found",
            )

    async def load_by_key_optional(
        self, key: tuple[EntityId, ADate]
    ) -> HabitStreakMark | None:
        """Load a habit streak mark by it's unique key."""
        result = await self._connection.execute(
            select(self._habit_streak_mark_table)
            .where(self._habit_streak_mark_table.c.habit_ref_id == key[0].as_int())
            .where(
                self._habit_streak_mark_table.c.date
                == self._realm_codec_registry.db_encode(key[1])
            )
        )
        result_x = result.first()
        if result_x is None:
            return None
        return self._row_to_entity(result_x)

    async def find_all(
        self, prefix: EntityId | list[EntityId]
    ) -> list[HabitStreakMark]:
        """Find all streak marks."""
        result = await self._connection.execute(
            select(self._habit_streak_mark_table).where(
                self._habit_streak_mark_table.c.habit_ref_id.in_(
                    [prefix.as_int()]
                    if isinstance(prefix, EntityId)
                    else [p.as_int() for p in prefix]
                )
            )
        )
        results = result.fetchall()
        return [self._row_to_entity(row) for row in results]

    async def upsert(self, habit_streak_mark: HabitStreakMark) -> None:
        """Upsert a habit streak mark."""
        query = (
            update(self._habit_streak_mark_table)
            .where(
                self._habit_streak_mark_table.c.habit_ref_id
                == habit_streak_mark.habit.as_int()
            )
            .where(
                self._habit_streak_mark_table.c.date
                == self._realm_codec_registry.db_encode(habit_streak_mark.date)
            )
            .values(
                **(
                    cast(
                        Mapping[str, RealmThing],
                        self._realm_codec_registry.db_encode(habit_streak_mark),
                    )
                ),
            )
        )
        result = await self._connection.execute(query)
        if result.rowcount == 0:
            await self.create(habit_streak_mark)

    async def upsert_all(self, habit_streak_marks: list[HabitStreakMark]) -> None:
        """Upsert a batch of habit streak marks in a single statement."""
        if not habit_streak_marks:
            return
        rows = [
            cast(
                Mapping[str, RealmThing],
                self._realm_codec_registry.db_encode(habit_streak_mark),
            )
            for habit_streak_mark in habit_streak_marks
        ]
        insert_stmt = pg_insert(self._habit_streak_mark_table).values(rows)
        upsert_stmt = insert_stmt.on_conflict_do_update(
            index_elements=["habit_ref_id", "date"],
            set_={
                "statuses": insert_stmt.excluded.statuses,
                "last_modified_time": insert_stmt.excluded.last_modified_time,
            },
        )
        await self._connection.execute(upsert_stmt)

    async def find_all_between_dates(
        self, habit_ref_id: EntityId, start_date: ADate, end_date: ADate
    ) -> list[HabitStreakMark]:
        """Find all streak marks between two dates."""
        result = await self._connection.execute(
            select(self._habit_streak_mark_table)
            .where(
                self._habit_streak_mark_table.c.habit_ref_id == habit_ref_id.as_int()
            )
            .where(
                self._habit_streak_mark_table.c.date
                >= self._realm_codec_registry.db_encode(start_date)
            )
            .where(
                self._habit_streak_mark_table.c.date
                <= self._realm_codec_registry.db_encode(end_date)
            )
        )
        results = result.fetchall()
        return [self._row_to_entity(row) for row in results]

    async def find_all_for_habits_between_dates(
        self, habit_ref_ids: list[EntityId], start_date: ADate, end_date: ADate
    ) -> list[HabitStreakMark]:
        """Find all streak marks between two dates for several habits at once."""
        if not habit_ref_ids:
            return []
        result = await self._connection.execute(
            select(self._habit_streak_mark_table)
            .where(
                self._habit_streak_mark_table.c.habit_ref_id.in_(
                    [ref_id.as_int() for ref_id in habit_ref_ids]
                )
            )
            .where(
                self._habit_streak_mark_table.c.date
                >= self._realm_codec_registry.db_encode(start_date)
            )
            .where(
                self._habit_streak_mark_table.c.date
                <= self._realm_codec_registry.db_encode(end_date)
            )
        )
        results = result.fetchall()
        return [self._row_to_entity(row) for row in results]

    async def find_active_dates_for_habits(
        self, habit_ref_ids: list[EntityId], start_date: ADate, end_date: ADate
    ) -> list[ADate]:
        """Find the dates between two on which any of the habits has a mark."""
        if not habit_ref_ids:
            return []
        marks = self._habit_streak_mark_table
        # Its own repository, below, has the whole of this table.
        inactive = table(
            "habit_streak_inactive_period",
            column("habit_ref_id", Integer),
            column("start_date", Date),
            column("end_date", Date),
            column("archived", Boolean),
        )
        result = await self._connection.execute(
            select(marks.c.date)
            .where(
                marks.c.habit_ref_id.in_([ref_id.as_int() for ref_id in habit_ref_ids])
            )
            .where(marks.c.date >= self._realm_codec_registry.db_encode(start_date))
            .where(marks.c.date <= self._realm_codec_registry.db_encode(end_date))
            .where(
                ~exists()
                .where(inactive.c.habit_ref_id == marks.c.habit_ref_id)
                .where(inactive.c.archived.is_(False))
                .where(inactive.c.start_date <= marks.c.date)
                .where(inactive.c.end_date >= marks.c.date)
            )
            .distinct()
            .order_by(marks.c.date)
        )
        return [ADate.from_date(row.date) for row in result]

    def _row_to_entity(self, row: RowType) -> HabitStreakMark:
        """Convert a row to an entity."""
        return self._realm_codec_registry.db_decode(
            HabitStreakMark, cast(Mapping[str, RealmThing], row._mapping)
        )


class PostgresHabitStreakInactivePeriodRepository(
    PostgresLeafEntityRepository[HabitStreakInactivePeriod],
    HabitStreakInactivePeriodRepository,
):
    """The PostgreSQL repository for habit streak inactive periods."""

    async def find_all_for_habit_overlapping(
        self,
        habit_ref_id: EntityId,
        start_date: ADate,
        end_date: ADate,
        allow_archived: bool = False,
    ) -> list[HabitStreakInactivePeriod]:
        """Find periods that overlap the inclusive date range."""
        query = (
            select(self._table)
            .where(self._table.c.habit_ref_id == habit_ref_id.as_int())
            .where(
                self._table.c.start_date
                <= self._realm_codec_registry.db_encode(end_date)
            )
            .where(
                self._table.c.end_date
                >= self._realm_codec_registry.db_encode(start_date)
            )
        )
        if not allow_archived:
            query = query.where(self._table.c.archived.is_(False))
        result = await self._connection.execute(query)
        return [self._row_to_entity(row) for row in result]

    async def find_all_for_habits_overlapping(
        self,
        habit_ref_ids: list[EntityId],
        start_date: ADate,
        end_date: ADate,
        allow_archived: bool = False,
    ) -> list[HabitStreakInactivePeriod]:
        """Find periods for several habits that overlap the inclusive date range."""
        if not habit_ref_ids:
            return []
        query = (
            select(self._table)
            .where(
                self._table.c.habit_ref_id.in_(
                    [ref_id.as_int() for ref_id in habit_ref_ids]
                )
            )
            .where(
                self._table.c.start_date
                <= self._realm_codec_registry.db_encode(end_date)
            )
            .where(
                self._table.c.end_date
                >= self._realm_codec_registry.db_encode(start_date)
            )
        )
        if not allow_archived:
            query = query.where(self._table.c.archived.is_(False))
        result = await self._connection.execute(query)
        return [self._row_to_entity(row) for row in result]
