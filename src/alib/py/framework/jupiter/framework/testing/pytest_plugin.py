"""What every unit test run sets up, whatever the project. See ADR 0027.

It is loaded by the unit tests' pytest config (`-p`), so no test imports it.

It gives the `sample_world` fixture, the framework's sample domain on a real
SQLite database, to the framework's storage and service tests.

It sets the Hypothesis profile: no deadline, since a test that goes through
a real database can be slow on a busy machine, and its example database kept
in pytest's cache directory, away from the code.
"""

from collections.abc import AsyncIterator
from pathlib import Path

import pytest
from hypothesis import HealthCheck, settings
from hypothesis.database import DirectoryBasedExampleDatabase
from jupiter.framework.testing.sample_world import SampleWorld
from jupiter.framework.testing.sample_world import sample_world as make_sample_world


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


@pytest.fixture()
async def sample_world(tmp_path: Path) -> AsyncIterator[SampleWorld]:
    """The framework's sample domain on a real SQLite database of its own."""
    async with make_sample_world(tmp_path) as world:
        yield world
