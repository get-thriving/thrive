"""Tests for the Postgres connection."""

import json
from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from jupiter.framework.storage.connection import ConnectionPrepareError
from jupiter.framework.storage.postgres import connection as postgres_connection
from jupiter.framework.storage.postgres.connection import PostgresConnection
from jupiter.framework.testing.postgres_server import PostgresServer
from sqlalchemy import (
    JSON,
    Column,
    Integer,
    MetaData,
    Table,
    func,
    insert,
    inspect,
    select,
)
from sqlalchemy.engine import make_url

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

_CONCURRENT_INDEX_MIGRATION = """
from alembic import op

revision = "0002"
down_revision = "0001"


def upgrade() -> None:
    with op.get_context().autocommit_block():
        op.execute("CREATE INDEX CONCURRENTLY ix_shelf_ref_id ON shelf (ref_id)")


def downgrade() -> None:
    op.execute("DROP INDEX ix_shelf_ref_id")
"""

_SHELF = Table("shelf", MetaData(), Column("ref_id", Integer, primary_key=True))


def _connection(directory: Path, db_url: str) -> PostgresConnection:
    """A connection with a one-migration alembic environment in a directory."""
    migrations = directory / "migrations"
    (migrations / "versions").mkdir(parents=True, exist_ok=True)
    (migrations / "env.py").write_text(_ENV_PY)
    (migrations / "versions" / "0001_shelf.py").write_text(_FIRST_MIGRATION)
    ini = directory / "alembic.ini"
    ini.write_text("[alembic]\nscript_location = unused\n")
    return PostgresConnection(
        PostgresConnection.Config(
            postgres_db_url=db_url,
            alembic_ini_path=ini,
            alembic_migrations_path=migrations,
        )
    )


@pytest.fixture()
async def db_url(postgres_server: PostgresServer) -> AsyncIterator[str]:
    """An empty database of its own."""
    url = await postgres_server.database_from()
    yield url
    await postgres_server.drop(url)


async def _tables(connection: PostgresConnection) -> set[str]:
    async with connection.sql_engine.connect() as conn:
        return set(await conn.run_sync(lambda c: inspect(c).get_table_names()))


async def test_prepare_migrates_to_the_head(tmp_path: Path, db_url: str) -> None:
    """The migrations run, and the tables they make are there."""
    connection = _connection(tmp_path, db_url)

    await connection.prepare()

    tables = await _tables(connection)
    await connection.dispose()
    assert tables == {"alembic_version", "shelf"}


async def test_a_migration_can_step_out_of_the_transaction(
    tmp_path: Path, db_url: str
) -> None:
    """For what cannot run in one, as building an index CONCURRENTLY."""
    connection = _connection(tmp_path, db_url)
    (tmp_path / "migrations" / "versions" / "0002_index.py").write_text(
        _CONCURRENT_INDEX_MIGRATION
    )

    await connection.prepare()

    async with connection.sql_engine.connect() as conn:
        indexes = await conn.run_sync(
            lambda c: {index["name"] for index in inspect(c).get_indexes("shelf")}
        )
    await connection.dispose()
    assert indexes == {"ix_shelf_ref_id"}


async def test_prepare_twice_migrates_once(tmp_path: Path, db_url: str) -> None:
    """A database at the head is left as it is."""
    connection = _connection(tmp_path, db_url)
    await connection.prepare()
    async with connection.sql_engine.begin() as conn:
        await conn.execute(insert(_SHELF).values(ref_id=1))

    await connection.prepare()

    async with connection.sql_engine.connect() as conn:
        count = (await conn.execute(select(func.count()).select_from(_SHELF))).scalar()
    await connection.dispose()
    assert count == 1


async def test_prepare_retries_then_fails_where_there_is_no_server(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """It waits for a server that is starting, then gives up."""
    monkeypatch.setattr(postgres_connection, "_MAX_PREPARE_ATTEMPTS", 2)
    monkeypatch.setattr(postgres_connection, "_PREPARE_RETRY_DELAY_SECONDS", 0.0)
    nowhere = f"postgresql+asyncpg://nobody@/db?host={tmp_path / 'no-server'}"
    connection = _connection(tmp_path, nowhere)

    with pytest.raises(ConnectionPrepareError, match="Failed to prepare") as error:
        await connection.prepare()
    await connection.dispose()
    assert isinstance(error.value.__cause__, OSError)


async def test_a_failed_transaction_keeps_nothing_done_in_a_savepoint(
    tmp_path: Path, db_url: str
) -> None:
    """A savepoint that was released is still part of the transaction around it."""
    connection = _connection(tmp_path, db_url)
    await connection.prepare()

    async def change_my_mind() -> None:
        async with connection.sql_engine.begin() as conn:
            async with conn.begin_nested():
                await conn.execute(insert(_SHELF).values(ref_id=1))
            raise RuntimeError("changed my mind")

    with pytest.raises(RuntimeError, match="changed my mind"):
        await change_my_mind()

    async with connection.sql_engine.connect() as conn:
        count = (await conn.execute(select(func.count()).select_from(_SHELF))).scalar()
    await connection.dispose()
    assert count == 0


async def test_json_is_written_the_way_pydantic_would(
    tmp_path: Path, db_url: str
) -> None:
    """Values JSON cannot hold as they are, such as paths, are written as text."""
    connection = _connection(tmp_path, db_url)
    things = Table(
        "things",
        MetaData(),
        Column("ref_id", Integer, primary_key=True),
        Column("data", JSON),
    )
    async with connection.sql_engine.begin() as conn:
        await conn.run_sync(things.metadata.create_all)
        await conn.execute(
            insert(things).values(ref_id=1, data={"where": Path("/a/b")})
        )
        raw = (await conn.exec_driver_sql("SELECT data::text FROM things")).scalar_one()
    await connection.dispose()
    assert json.loads(raw) == {"where": "/a/b"}


async def test_nuke_drops_everything(tmp_path: Path, db_url: str) -> None:
    """Every table goes, and the schema is there to migrate again."""
    connection = _connection(tmp_path, db_url)
    await connection.prepare()

    connection.nuke()

    assert await _tables(connection) == set()
    await connection.prepare()
    assert await _tables(connection) == {"alembic_version", "shelf"}
    await connection.dispose()


async def test_the_engine_is_on_the_configured_database(
    tmp_path: Path, db_url: str
) -> None:
    """The engine connects where the config says."""
    connection = _connection(tmp_path, db_url)

    assert connection.sql_engine.url.database == make_url(db_url).database
    await connection.dispose()
