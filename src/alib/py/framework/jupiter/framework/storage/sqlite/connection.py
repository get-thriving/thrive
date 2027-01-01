"""The SQLite connection."""

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Final, Protocol, cast

import sqlalchemy.exc
from alembic import command
from alembic.config import Config
from jupiter.framework.storage.connection import Connection, ConnectionPrepareError
from pydantic_core import to_jsonable_python
from sqlalchemy import event
from sqlalchemy.engine import Connection as SyncConnection
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine


class SqliteConnection(Connection):
    """A connection to the file backed Sqlite storage engine."""

    @dataclass(frozen=True)
    class Config:
        """Config for a Sqlite metric engine."""

        sqlite_db_url: str
        alembic_ini_path: Path
        alembic_migrations_path: Path

    _config: Final[Config]
    _sql_engine: Final[AsyncEngine]

    def __init__(self, config: Config) -> None:
        """Constructor."""
        self._config = config
        self._sql_engine = create_async_engine(
            config.sqlite_db_url,
            future=True,
            json_serializer=lambda *a, **kw: json.dumps(
                to_jsonable_python(*a, **kw),
            ),
            # connect_args={"detect_types": sqlite3.PARSE_DECLTYPES | sqlite3.PARSE_COLNAMES}
        )
        _begin_transactions_ourselves(self._sql_engine)

    async def prepare(self) -> None:
        """Prepare the Sqlite storage."""
        try:
            async with self._sql_engine.begin() as connection:

                def do_alembic_upgrade(sync_conn: SyncConnection) -> None:
                    alembic_cfg = Config(str(self._config.alembic_ini_path))
                    alembic_cfg.set_section_option(
                        "alembic",
                        "script_location",
                        str(self._config.alembic_migrations_path).replace("%", "%%"),
                    )
                    alembic_cfg.set_main_option(
                        # The config is a ConfigParser, where a "%" starts an
                        # interpolation: one in a URL (an encoded password, a
                        # socket path) is doubled to stay itself.
                        "sqlalchemy.url",
                        self._config.sqlite_db_url.replace("%", "%%"),
                    )

                    # Give Alembic a *sync* connection
                    alembic_cfg.attributes["connection"] = sync_conn

                    command.upgrade(alembic_cfg, "head")

                await connection.run_sync(do_alembic_upgrade)
        except sqlalchemy.exc.OperationalError as exc:
            raise ConnectionPrepareError("Failed to prepare Sqlite connection") from exc

    async def dispose(self) -> None:
        """Close the Sqlite storage."""
        await self._sql_engine.dispose()

    def nuke(self) -> None:
        """Completely destroy the Sqlite storage."""
        real_path = make_url(self._config.sqlite_db_url).database
        if real_path is None:
            raise ConnectionPrepareError("The Sqlite database URL names no file")
        Path(real_path).unlink()

    @property
    def sql_engine(self) -> AsyncEngine:
        """The raw SQLite engine object."""
        return self._sql_engine


def _begin_transactions_ourselves(engine: AsyncEngine) -> None:
    """Start each transaction here, and not in the driver, at its first write.

    The sqlite3 driver starts a transaction only before a write, and not before
    a SAVEPOINT. The first `begin_nested` of a unit of work then opened a
    savepoint outside any transaction, which SQLite treats as a transaction of
    its own, and releasing it committed the writes in it: a unit of work that
    failed afterwards kept them.

    Starting it before the first read instead, with a plain BEGIN, has a fault of
    its own. SQLite does not let a transaction that has read go on to write while
    another process is writing: it fails at once with "database is locked",
    without waiting. So the reads ahead of the first write stay outside, and the
    transaction asks for the right to write as it starts (IMMEDIATE), which waits
    for the others to be done.
    """

    @event.listens_for(engine.sync_engine, "connect")
    def _no_driver_transactions(dbapi_connection: object, _record: object) -> None:
        cast(_DbapiConnection, dbapi_connection).isolation_level = None

    @event.listens_for(engine.sync_engine, "before_cursor_execute")
    def _begin_before_a_write(
        connection: SyncConnection,
        cursor: object,
        statement: str,
        *_rest: object,
    ) -> None:
        if statement.lstrip().upper().startswith(_READS):
            return
        dbapi_connection = cast(
            _DbapiConnection, connection.connection.dbapi_connection
        )
        if not dbapi_connection.driver_connection.in_transaction:
            cast(_Cursor, cursor).execute("BEGIN IMMEDIATE")


# How the statements start that do not need a transaction. What is not known to be
# a read counts as a write.
_READS: Final[tuple[str, ...]] = ("SELECT", "PRAGMA")


class _DriverConnection(Protocol):
    """The part of an aiosqlite connection that is used above."""

    in_transaction: bool


class _DbapiConnection(Protocol):
    """The part of SQLAlchemy's wrapper of it that is used above."""

    isolation_level: str | None
    driver_connection: _DriverConnection


class _Cursor(Protocol):
    """The part of a cursor that is used above."""

    def execute(self, operation: str) -> object:
        """Run a statement."""
