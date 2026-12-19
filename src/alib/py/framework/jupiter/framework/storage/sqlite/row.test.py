"""Tests for the type of the rows the SQLite repositories read."""

from jupiter.framework.storage.sqlite.row import RowType
from jupiter.framework.testing.sample_world import SampleWorld
from sqlalchemy import text
from sqlalchemy.engine import Row


async def test_what_a_query_gives_back_is_a_row(sample_world: SampleWorld) -> None:
    """Rows are SQLAlchemy's, of any columns."""
    async with sample_world.connection.sql_engine.connect() as conn:
        row: RowType = (await conn.execute(text("SELECT 1 AS one"))).one()

    assert isinstance(row, Row)
    assert row.one == 1
