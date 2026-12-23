"""The PostgreSQL connection."""

import asyncio
import json
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Final

import sqlalchemy.exc
from alembic import command
from alembic.config import Config
from jupiter.framework.storage.connection import Connection, ConnectionPrepareError
from pydantic_core import to_jsonable_python
from sqlalchemy import text
from sqlalchemy.engine import Connection as SyncConnection
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine
from sqlalchemy.pool import NullPool

_MAX_PREPARE_ATTEMPTS: Final[int] = 60
_PREPARE_RETRY_DELAY_SECONDS: Final[float] = 1.0


class PostgresConnection(Connection):
    """A connection to PostgreSQL storage."""

    @dataclass(frozen=True)
    class Config:
        """Config for a PostgreSQL storage engine."""

        postgres_db_url: str
        alembic_ini_path: Path
        alembic_migrations_path: Path

    _config: Final[Config]
    _sql_engine: Final[AsyncEngine]

    def __init__(self, config: Config) -> None:
        """Constructor."""
        self._config = config
        self._sql_engine = create_async_engine(
            config.postgres_db_url,
            future=True,
            json_serializer=lambda *a, **kw: json.dumps(
                to_jsonable_python(*a, **kw),
            ),
        )

    async def prepare(self) -> None:
        """Prepare the PostgreSQL storage."""
        last_exc: BaseException | None = None
        for attempt in range(1, _MAX_PREPARE_ATTEMPTS + 1):
            try:
                # A connection with no transaction of its own: Alembic opens the
                # one the migrations run in, and so can step out of it for what
                # cannot run in one, as building an index CONCURRENTLY.
                async with self._sql_engine.connect() as connection:

                    def do_alembic_upgrade(sync_conn: SyncConnection) -> None:
                        alembic_cfg = Config(str(self._config.alembic_ini_path))
                        alembic_cfg.set_section_option(
                            "alembic",
                            "script_location",
                            str(self._config.alembic_migrations_path).replace(
                                "%", "%%"
                            ),
                        )
                        alembic_cfg.set_main_option(
                            # The config is a ConfigParser, where a "%" starts an
                            # interpolation: one in a URL (an encoded password, a
                            # socket path) is doubled to stay itself.
                            "sqlalchemy.url",
                            self._config.postgres_db_url.replace("%", "%%"),
                        )

                        # Give Alembic a *sync* connection
                        alembic_cfg.attributes["connection"] = sync_conn

                        command.upgrade(alembic_cfg, "head")

                    await connection.run_sync(do_alembic_upgrade)
                return
            except (sqlalchemy.exc.OperationalError, OSError, ConnectionError) as exc:
                last_exc = exc
                if attempt == _MAX_PREPARE_ATTEMPTS:
                    break
                await asyncio.sleep(_PREPARE_RETRY_DELAY_SECONDS)

        raise ConnectionPrepareError(
            "Failed to prepare PostgreSQL connection",
        ) from last_exc

    async def dispose(self) -> None:
        """Close the PostgreSQL storage."""
        await self._sql_engine.dispose()

    def nuke(self) -> None:
        """Completely destroy all objects in the public schema (destructive).

        It goes through the connection's own async driver, on an event loop of
        its own in a thread of its own, so it works whether or not the caller is
        in one already.
        """

        async def drop_everything() -> None:
            engine = create_async_engine(
                self._config.postgres_db_url, poolclass=NullPool
            )
            try:
                async with engine.begin() as conn:
                    await conn.execute(text("DROP SCHEMA IF EXISTS public CASCADE"))
                    await conn.execute(text("CREATE SCHEMA public"))
                    await conn.execute(text("GRANT ALL ON SCHEMA public TO public"))
            finally:
                await engine.dispose()

        with ThreadPoolExecutor(max_workers=1) as executor:
            executor.submit(asyncio.run, drop_everything()).result()

    @property
    def sql_engine(self) -> AsyncEngine:
        """The raw PostgreSQL engine object."""
        return self._sql_engine
