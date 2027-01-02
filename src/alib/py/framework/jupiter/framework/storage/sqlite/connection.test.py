"""Tests for the SQLite connection."""

import asyncio
from pathlib import Path

import pytest
from jupiter.framework.storage.connection import ConnectionPrepareError
from jupiter.framework.storage.sqlite.connection import SqliteConnection
from sqlalchemy import Column, Integer, MetaData, Table, func, insert, inspect, select

_ENV_PY = """
from alembic import context

connection = context.config.attributes["connection"]
context.configure(connection=connection, target_metadata=None)
with context.begin_transaction():
    context.run_migrations()
"""

_FIRST_MIGRATION = """
import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade() -> None:
    op.create_table("shelf", sa.Column("ref_id", sa.Integer, primary_key=True))


def downgrade() -> None:
    op.drop_table("shelf")
"""


def _connection(directory: Path, db_url: str | None = None) -> SqliteConnection:
    """A connection with a one-migration alembic environment in a directory."""
    migrations = directory / "migrations"
    (migrations / "versions").mkdir(parents=True, exist_ok=True)
    (migrations / "env.py").write_text(_ENV_PY)
    (migrations / "versions" / "0001_shelf.py").write_text(_FIRST_MIGRATION)
    ini = directory / "alembic.ini"
    ini.write_text("[alembic]\nscript_location = unused\n")
    return SqliteConnection(
        SqliteConnection.Config(
            sqlite_db_url=db_url or f"sqlite+aiosqlite:///{directory / 'db.sqlite'}",
            alembic_ini_path=ini,
            alembic_migrations_path=migrations,
        )
    )


async def test_prepare_migrates_to_the_head(tmp_path: Path) -> None:
    """The migrations run, and the tables they make are there."""
    connection = _connection(tmp_path)

    await connection.prepare()

    async with connection.sql_engine.connect() as conn:
        tables = await conn.run_sync(lambda c: inspect(c).get_table_names())
    await connection.dispose()
    assert set(tables) == {"alembic_version", "shelf"}


async def test_prepare_fails_where_the_database_cannot_be(tmp_path: Path) -> None:
    """A database in a folder that does not exist cannot be opened."""
    connection = _connection(
        tmp_path, f"sqlite+aiosqlite:///{tmp_path / 'nowhere' / 'db.sqlite'}"
    )

    with pytest.raises(ConnectionPrepareError, match="Failed to prepare"):
        await connection.prepare()
    await connection.dispose()


async def test_a_failed_transaction_keeps_nothing_done_in_a_savepoint(
    tmp_path: Path,
) -> None:
    """A savepoint that was released is still part of the transaction around it."""
    connection = _connection(tmp_path)
    await connection.prepare()
    shelf = Table("shelf", MetaData(), Column("ref_id", Integer, primary_key=True))

    async def change_my_mind() -> None:
        async with connection.sql_engine.begin() as conn:
            async with conn.begin_nested():
                await conn.execute(insert(shelf).values(ref_id=1))
            raise RuntimeError("changed my mind")

    with pytest.raises(RuntimeError, match="changed my mind"):
        await change_my_mind()

    async with connection.sql_engine.connect() as conn:
        count = (await conn.execute(select(func.count()).select_from(shelf))).scalar()
    await connection.dispose()
    assert count == 0


async def test_a_transaction_that_read_waits_for_another_to_write(
    tmp_path: Path,
) -> None:
    """Two services share the database, and one writes between another's read and write."""
    ours = _connection(tmp_path)
    await ours.prepare()
    theirs = _connection(tmp_path)
    shelf = Table("shelf", MetaData(), Column("ref_id", Integer, primary_key=True))
    count = select(func.count()).select_from(shelf)
    they_wrote = asyncio.Event()
    we_read = asyncio.Event()

    async def they_write() -> None:
        async with theirs.sql_engine.begin() as conn:
            await conn.execute(insert(shelf).values(ref_id=1))
            they_wrote.set()
            await we_read.wait()
            # Long enough for our write to find the database taken.
            await asyncio.sleep(0.2)

    async def we_read_and_write() -> None:
        await they_wrote.wait()
        async with ours.sql_engine.begin() as conn:
            await conn.execute(count)
            we_read.set()
            await conn.execute(insert(shelf).values(ref_id=2))

    await asyncio.gather(they_write(), we_read_and_write())

    async with ours.sql_engine.connect() as conn:
        rows = (await conn.execute(count)).scalar()
    await ours.dispose()
    await theirs.dispose()
    assert rows == 2


async def test_nuke_deletes_the_database_file(tmp_path: Path) -> None:
    """For the async URLs as well as the plain ones."""
    connection = _connection(tmp_path)
    await connection.prepare()
    await connection.dispose()

    connection.nuke()

    assert not (tmp_path / "db.sqlite").exists()


def test_nuke_refuses_a_database_with_no_file(tmp_path: Path) -> None:
    """An in-memory database has no file to delete."""
    connection = _connection(tmp_path, "sqlite+aiosqlite://")

    with pytest.raises(ConnectionPrepareError, match="names no file"):
        connection.nuke()


async def test_prepare_takes_a_url_with_a_percent_in_it(tmp_path: Path) -> None:
    """Alembic's config would read a "%" as the start of an interpolation."""
    directory = tmp_path / "100%"
    directory.mkdir()
    connection = _connection(directory)

    await connection.prepare()

    await connection.dispose()
    assert (directory / "db.sqlite").exists()
