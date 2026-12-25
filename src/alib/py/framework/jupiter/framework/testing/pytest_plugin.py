"""What every unit test run sets up, whatever the project. See ADR 0027.

It is loaded by the unit tests' pytest config (`-p`), so no test imports it.

It gives the framework's tests its sample domain on a real database:

* `sample_world`: on SQLite, then again on Postgres (the test runs twice);
* `sqlite_sample_world` and `postgres_sample_world`: on the one backend, for the
  tests of that backend's storage.

The Postgres ones run on `postgres_server`, a throwaway server each test worker
starts the first time a test needs it (`PostgresServer`).

`--storage sqlite|postgres` says what the projects' own tests run on (SQLite
unless told otherwise); their fixtures read it with `storage_backend`. The
framework's tests above do not depend on it: they run on both.

`--shard i/n` runs the i-th of n parts of the tests, for running them on n
machines side by side. The test files are dealt out in the order of their
paths, one to each part in turn, so that each part gets some of every area.

It sets the Hypothesis profile: no deadline, since a test that goes through
a real database can be slow on a busy machine, and its example database kept
in pytest's cache directory, away from the code.

The sample domain is imported only once a fixture runs: pytest loads this
plugin before coverage starts, and a module imported then would count as never
run.
"""

from __future__ import annotations

from collections.abc import AsyncIterator, Iterator
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from hypothesis import HealthCheck, settings
from hypothesis.database import DirectoryBasedExampleDatabase
from jupiter.framework.testing.postgres_server import PostgresServer
from jupiter.framework.testing.storage_backend import BACKENDS, Backend

if TYPE_CHECKING:
    from jupiter.framework.testing.sample_world import (
        AnySampleWorld,
        PostgresSampleWorld,
        SqliteSampleWorld,
    )


def pytest_addoption(parser: pytest.Parser) -> None:
    """Add `--storage`, the backend the projects' own tests run on."""
    parser.addoption(
        "--storage",
        choices=BACKENDS,
        default="sqlite",
        help="The storage the unit tests run on, where they can run on either.",
    )
    parser.addoption(
        "--shard",
        default=None,
        help="Run only the i-th of n parts of the tests (i/n).",
    )


def pytest_configure(config: pytest.Config) -> None:
    """Register and load the Hypothesis profile for unit tests."""
    # pytest's cache plugin sets `config.cache` before any other plugin runs.
    database_dir = Path(config.cache.mkdir("hypothesis"))
    settings.register_profile(
        "unit-tests",
        deadline=None,
        max_examples=50,
        database=DirectoryBasedExampleDatabase(database_dir),
        suppress_health_check=[HealthCheck.function_scoped_fixture],
    )
    settings.load_profile("unit-tests")


def pytest_collection_modifyitems(
    config: pytest.Config, items: list[pytest.Item]
) -> None:
    """Keep only the tests of this run's part, with `--shard i/n`."""
    shard: str | None = config.getoption("--shard")
    if shard is None:
        return
    index, _, count = shard.partition("/")
    if not (index.isdigit() and count.isdigit() and 1 <= int(index) <= int(count)):
        raise pytest.UsageError(f"--shard wants i/n, with 1 <= i <= n, not {shard}")
    files = sorted({item.path for item in items})
    ours = {path for at, path in enumerate(files) if at % int(count) == int(index) - 1}
    kept = [item for item in items if item.path in ours]
    config.hook.pytest_deselected(
        items=[item for item in items if item.path not in ours]
    )
    items[:] = kept


@pytest.fixture(scope="session")
def storage_backend(pytestconfig: pytest.Config) -> Backend:
    """The storage the projects' own tests run on, as `--storage` says."""
    backend: Backend = pytestconfig.getoption("storage")
    return backend


@pytest.fixture(scope="session")
def postgres_server() -> Iterator[PostgresServer]:
    """A Postgres server for this test worker, started when first asked for."""
    server = PostgresServer.from_environment()
    try:
        yield server
    finally:
        server.stop()


@pytest.fixture()
async def sqlite_sample_world(tmp_path: Path) -> AsyncIterator[SqliteSampleWorld]:
    """The framework's sample domain on a SQLite database of its own."""
    from jupiter.framework.testing.sample_world import sample_world as make_sample_world

    async with make_sample_world(tmp_path) as world:
        yield world


@pytest.fixture()
async def postgres_sample_world(
    postgres_server: PostgresServer,
) -> AsyncIterator[PostgresSampleWorld]:
    """The framework's sample domain on a Postgres database of its own."""
    from jupiter.framework.testing.sample_world import (
        postgres_sample_world as make_postgres_sample_world,
    )

    async with make_postgres_sample_world(postgres_server) as world:
        yield world


@pytest.fixture(params=BACKENDS)
async def sample_world(
    request: pytest.FixtureRequest, tmp_path: Path
) -> AsyncIterator[AnySampleWorld]:
    """The framework's sample domain on SQLite, and again on Postgres."""
    from jupiter.framework.testing.sample_world import (
        postgres_sample_world as make_postgres_sample_world,
    )
    from jupiter.framework.testing.sample_world import sample_world as make_sample_world

    if request.param == "sqlite":
        async with make_sample_world(tmp_path) as world:
            yield world
    else:
        server: PostgresServer = request.getfixturevalue("postgres_server")
        async with make_postgres_sample_world(server) as pg_world:
            yield pg_world
