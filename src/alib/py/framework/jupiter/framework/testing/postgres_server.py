"""A throwaway PostgreSQL server for the unit tests. See ADR 0027.

Postgres has no in-memory mode, so a test run starts a real server of its own:
`initdb` in a temporary directory, then `pg_ctl start`, listening on a Unix
socket only and with durability off (no `fsync`, no synchronous commit), which
makes it about as fast as a server can be. It takes under a second to start, and
each test worker (pytest-xdist) starts its own.

A test does not migrate a database. A schema is built once into a template
database (`template`), and each test gets a copy of it (`database_from`), which
takes tens of milliseconds.

Where the server programs come from, first found first:

* `TEST_POSTGRES_BIN_DIR`, a directory with `initdb` and `pg_ctl`;
* `pg_ctl` on the `PATH`, as `mise install` puts the version the repository pins;
* `pg_config --bindir`;
* the newest of `/usr/lib/postgresql/*/bin`, where Debian and Ubuntu put them.

Postgres refuses to run as root. Run as root, the server runs as the `postgres`
user, if there is one.

`TEST_POSTGRES_URL` (`postgresql://user:password@host:port/database`) points the
tests at a server that is already running, such as a CI service container,
instead. Its user must be allowed to create databases; the tests make theirs
under a name of their own and drop them when the run ends.
"""

import asyncio
import atexit
import os
import pwd
import shutil
import subprocess  # nosec B404 - runs the Postgres server programs only
import tempfile
import uuid
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final

import asyncpg  # type: ignore[import-untyped]
from sqlalchemy.engine import URL, make_url

BIN_DIR_ENV: Final[str] = "TEST_POSTGRES_BIN_DIR"
URL_ENV: Final[str] = "TEST_POSTGRES_URL"

_SUPERUSER: Final[str] = "postgres"
_RUN_AS_WHEN_ROOT: Final[str] = "postgres"
_SERVER_SETTINGS: Final[tuple[str, ...]] = (
    "listen_addresses=",
    "fsync=off",
    "synchronous_commit=off",
    "full_page_writes=off",
    "max_connections=200",
    "timezone=UTC",
)
_STARTUP_TIMEOUT_SECONDS: Final[int] = 60


class PostgresServerError(Exception):
    """A server could not be found, started or used."""


def find_bin_dir() -> Path:
    """The directory of the Postgres server programs. See the module docs."""
    from_env = os.environ.get(BIN_DIR_ENV)
    if from_env:
        bin_dir = Path(from_env)
        if not (bin_dir / "pg_ctl").exists():
            raise PostgresServerError(f"{BIN_DIR_ENV}={from_env} has no pg_ctl")
        return bin_dir
    on_path = shutil.which("pg_ctl")
    if on_path:
        return Path(on_path).resolve().parent
    pg_config = shutil.which("pg_config")
    if pg_config:
        result = subprocess.run(  # nosec B603 - a program found on the PATH
            [pg_config, "--bindir"], capture_output=True, text=True, check=False
        )
        bin_dir = Path(result.stdout.strip())
        if result.returncode == 0 and (bin_dir / "pg_ctl").exists():
            return bin_dir
    debian = sorted(
        Path("/usr/lib/postgresql").glob("*/bin/pg_ctl"),
        key=lambda p: (
            int(p.parent.parent.name) if p.parent.parent.name.isdigit() else 0
        ),
    )
    if debian:
        return debian[-1].parent
    raise PostgresServerError(
        "The unit tests need the Postgres server programs (initdb, pg_ctl), and "
        f"none were found. Install them (`mise install`), set {BIN_DIR_ENV} to "
        f"their directory, or set {URL_ENV} to a running server."
    )


@dataclass
class PostgresServer:
    """A server the tests make their databases on.

    `start` starts one of its own, `connect` uses one that is already running.
    `stop` drops what the tests made and stops a server they started.
    """

    url: URL
    name_prefix: str
    data_dir: Path | None = None
    bin_dir: Path | None = None
    run_as: str | None = None
    _databases: list[str] = field(default_factory=list)
    _templates: dict[str, str] = field(default_factory=dict)
    _server_version: int | None = None
    _stopped: bool = False

    @staticmethod
    def from_environment() -> "PostgresServer":
        """The server `TEST_POSTGRES_URL` names, or else a new one of our own."""
        external = os.environ.get(URL_ENV)
        if external:
            return PostgresServer.connect(external)
        return PostgresServer.start()

    @staticmethod
    def connect(url: str) -> "PostgresServer":
        """Use a server that is already running."""
        parsed = make_url(url).set(drivername="postgresql+asyncpg")
        return PostgresServer(url=parsed, name_prefix=_unique_prefix())

    @staticmethod
    def start(bin_dir: Path | None = None) -> "PostgresServer":
        """Start a server of our own, in a new temporary directory."""
        bin_dir = bin_dir or find_bin_dir()
        run_as = _RUN_AS_WHEN_ROOT if os.geteuid() == 0 else None
        if run_as is not None:
            try:
                owner = pwd.getpwnam(run_as)
            except KeyError as err:
                raise PostgresServerError(
                    f"Postgres cannot run as root, and there is no {run_as} user "
                    "to run it as"
                ) from err
        base_dir = Path(tempfile.mkdtemp(prefix="unit-tests-postgres-"))
        if run_as is not None:
            os.chown(base_dir, owner.pw_uid, owner.pw_gid)
        data_dir = base_dir / "data"
        server = PostgresServer(
            url=URL.create(
                "postgresql+asyncpg",
                username=_SUPERUSER,
                database="postgres",
                query={"host": str(base_dir)},
            ),
            name_prefix="",
            data_dir=data_dir,
            bin_dir=bin_dir,
            run_as=run_as,
        )
        server._run(
            "initdb",
            "--pgdata",
            str(data_dir),
            "--username",
            _SUPERUSER,
            "--auth",
            "trust",
            "--encoding",
            "UTF8",
            "--locale",
            "C",
            "--no-sync",
            "--no-instructions",
        )
        options = " ".join(
            [f"-k {base_dir}"] + [f"-c {setting}" for setting in _SERVER_SETTINGS]
        )
        server._run(
            "pg_ctl",
            "start",
            "--pgdata",
            str(data_dir),
            "--wait",
            "--timeout",
            str(_STARTUP_TIMEOUT_SECONDS),
            "--log",
            str(base_dir / "server.log"),
            "--options",
            options,
        )
        atexit.register(server.stop)
        return server

    def database_url(self, database: str) -> str:
        """The SQLAlchemy URL of a database on the server, for asyncpg."""
        return self.url.set(database=database).render_as_string(hide_password=False)

    async def template(
        self,
        key: str,
        build: Callable[[str], Awaitable[None]],
        *,
        based_on: str | None = None,
    ) -> str:
        """A template database, built once per server by `build`, given its URL.

        It starts empty, or as a copy of another template (`based_on`). `build`
        must close every connection it opened: a database is only copied while
        nobody is connected to it.
        """
        if key in self._templates:
            return self._templates[key]
        name = f"{self.name_prefix}template_{key}"
        await self._admin(f'DROP DATABASE IF EXISTS "{name}"')
        await self._create(name, based_on)
        self._databases.append(name)
        await build(self.database_url(name))
        self._templates[key] = name
        return name

    async def database_from(self, template: str | None = None) -> str:
        """A new database, a copy of a template or else empty. Gives its URL."""
        name = f"{self.name_prefix}test_{uuid.uuid4().hex[:16]}"
        await self._create(name, template)
        self._databases.append(name)
        return self.database_url(name)

    async def drop(self, database_url: str) -> None:
        """Drop a database `database_from` made, closing what is still connected."""
        name = make_url(database_url).database
        if name is None:
            return
        await self._admin(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
        if name in self._databases:
            self._databases.remove(name)

    def stop(self) -> None:
        """Drop what the tests made, and stop the server if it is our own."""
        if self._stopped:
            return
        self._stopped = True
        if self.data_dir is None:
            asyncio.run(self._drop_all())
            return
        self._run(
            "pg_ctl", "stop", "--pgdata", str(self.data_dir), "--mode", "immediate"
        )
        shutil.rmtree(self.data_dir.parent, ignore_errors=True)

    async def _create(self, name: str, template: str | None) -> None:
        # Copying the files is faster than the default of writing the copy to
        # the WAL (Postgres 15 and on), with durability off.
        strategy = " STRATEGY FILE_COPY" if await self._version() >= 15 else ""
        source = template or "template0"
        await self._admin(f'CREATE DATABASE "{name}" TEMPLATE "{source}"{strategy}')

    async def _drop_all(self) -> None:
        for name in list(self._databases):
            await self._admin(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)')
        self._databases.clear()

    async def _version(self) -> int:
        if self._server_version is None:
            connection = await self._connect_admin()
            try:
                self._server_version = int(connection.get_server_version().major)
            finally:
                await connection.close()
        return self._server_version

    async def _admin(self, statement: str) -> None:
        connection = await self._connect_admin()
        try:
            await connection.execute(statement)
        finally:
            await connection.close()

    async def _connect_admin(self) -> asyncpg.Connection:
        url = self.url
        return await asyncpg.connect(
            user=url.username,
            password=url.password,
            host=url.query.get("host", url.host),
            port=url.port,
            database=url.database or "postgres",
        )

    def _run(self, program: str, *args: str) -> None:
        assert self.bin_dir is not None  # nosec B101 - only for a server we start
        command = [str(self.bin_dir / program), *args]
        if self.run_as is not None:
            command = ["runuser", "-u", self.run_as, "--", *command]
        result = subprocess.run(  # nosec B603 - the Postgres programs, our args
            command, capture_output=True, text=True, check=False
        )
        if result.returncode != 0:
            raise PostgresServerError(
                f"{program} failed ({result.returncode}): {result.stderr.strip()}"
            )


def _unique_prefix() -> str:
    return f"ut_{os.getpid()}_{uuid.uuid4().hex[:6]}_"
