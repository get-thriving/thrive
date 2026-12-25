"""The SQLite storage of the sample domain's reviews.

The storage engine makes a repository for each entity, but not for records:
each record type brings its own, as a project's do. It is kept out of the sample
domain's package, the way a project keeps its storage out of its domain.
"""

from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.entity import ParentLink
from jupiter.framework.storage.repository import (
    RecordAlreadyExistsError,
    RecordNotFoundError,
)
from jupiter.framework.storage.sqlite.repository import SqliteRecordRepository
from jupiter.framework.storage.sqlite.row import RowType
from jupiter.framework.testing.sample.review import Review
from jupiter.framework.testing.sample.review_repository import ReviewRepository
from sqlalchemy import (
    Column,
    ColumnElement,
    DateTime,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    delete,
    insert,
    select,
    update,
)
from sqlalchemy.exc import IntegrityError


def build_review_table(metadata: MetaData) -> Table:
    """The table of the reviews."""
    return Table(
        "review",
        metadata,
        Column(
            "book_ref_id",
            Integer,
            ForeignKey("book.ref_id"),
            primary_key=True,
        ),
        Column("reader", String, primary_key=True),
        Column("stars", Integer, nullable=False),
        Column("created_time", DateTime, nullable=False),
        Column("last_modified_time", DateTime, nullable=False),
        keep_existing=True,
    )


class SqliteReviewRepository(
    SqliteRecordRepository[Review, tuple[EntityId, str]], ReviewRepository
):
    """The reviews, in their own table."""

    @property
    def _table(self) -> Table:
        return build_review_table(self._metadata)

    def _row(self, record: Review) -> dict[str, object]:
        return {
            "book_ref_id": record.book.ref_id.as_int(),
            "reader": record.reader,
            "stars": record.stars,
            "created_time": self._realm_codec_registry.db_encode(record.created_time),
            "last_modified_time": self._realm_codec_registry.db_encode(
                record.last_modified_time
            ),
        }

    def _review(self, row: RowType) -> Review:
        return Review(
            book=ParentLink(EntityId(str(row.book_ref_id))),
            reader=row.reader,
            stars=row.stars,
            created_time=self._realm_codec_registry.db_decode(
                Timestamp, row.created_time
            ),
            last_modified_time=self._realm_codec_registry.db_decode(
                Timestamp, row.last_modified_time
            ),
        )

    def _where_key(
        self, key: tuple[EntityId, str]
    ) -> tuple[ColumnElement[bool], ColumnElement[bool]]:
        return (
            self._table.c.book_ref_id == key[0].as_int(),
            self._table.c.reader == key[1],
        )

    async def create(self, record: Review) -> Review:
        """Create a review."""
        try:
            async with self._connection.begin_nested():
                await self._connection.execute(
                    insert(self._table).values(**self._row(record))
                )
        except IntegrityError as err:
            raise RecordAlreadyExistsError(
                f"Review of {record.book.ref_id} by {record.reader} already exists"
            ) from err
        return record

    async def save(self, record: Review) -> Review:
        """Save a review."""
        result = await self._connection.execute(
            update(self._table)
            .where(*self._where_key((record.book.ref_id, record.reader)))
            .values(**self._row(record))
        )
        if result.rowcount == 0:
            raise RecordNotFoundError(
                f"Review of {record.book.ref_id} by {record.reader} does not exist"
            )
        return record

    async def remove(self, key: tuple[EntityId, str]) -> None:
        """Remove a review."""
        result = await self._connection.execute(
            delete(self._table).where(*self._where_key(key))
        )
        if result.rowcount == 0:
            raise RecordNotFoundError(f"Review {key} does not exist")

    async def load_by_key_optional(self, key: tuple[EntityId, str]) -> Review | None:
        """A review by its book and reader, if there is one."""
        row = (
            await self._connection.execute(
                select(self._table).where(*self._where_key(key))
            )
        ).first()
        return None if row is None else self._review(row)

    async def find_all(self, parent_ref_id: EntityId | list[EntityId]) -> list[Review]:
        """The reviews of a book, or of books."""
        ids = parent_ref_id if isinstance(parent_ref_id, list) else [parent_ref_id]
        rows = await self._connection.execute(
            select(self._table)
            .where(self._table.c.book_ref_id.in_([i.as_int() for i in ids]))
            .order_by(self._table.c.book_ref_id, self._table.c.reader)
        )
        return [self._review(row) for row in rows]
