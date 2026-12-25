"""Tests for the CLI's configuration."""

from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace

import dotenv
import pytest
from jupiter.cli.config import (
    JupiterCliAppForm,
    JupiterCliProperties,
    build_cli_properties,
)
from jupiter.core.testing.global_properties import make_global_properties


def _record_loads(loaded: list[Path]) -> Callable[[Path, bool], bool]:
    """A `load_dotenv` that says which file it was given, and loads nothing."""

    def _load_dotenv(dotenv_path: Path, verbose: bool) -> bool:
        loaded.append(dotenv_path)
        return True

    return _load_dotenv


def test_the_properties_come_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """After the CLI's Config.project, the nearest one up from its code."""
    loaded: list[Path] = []
    monkeypatch.setattr(dotenv, "load_dotenv", _record_loads(loaded))
    monkeypatch.setenv("DOCS_URL", "https://docs.test")
    monkeypatch.setenv("DOCS_INIT_WORKSPACE_URL", "https://docs.test/init")
    monkeypatch.setenv("SESSION_INFO_PATH", "/tmp/session.json")  # nosec B108
    monkeypatch.setenv("SQLITE_DB_URL", "sqlite+aiosqlite:///jupiter.sqlite")
    monkeypatch.setenv("ALEMBIC_INI_PATH", "alembic.ini")
    monkeypatch.setenv("ALEMBIC_MIGRATIONS_PATH", "migrations")
    monkeypatch.setenv("AUTH_TOKEN_SECRET", "a-secret")

    assert build_cli_properties() == JupiterCliProperties(
        docs_url="https://docs.test",
        docs_init_workspace_url="https://docs.test/init",
        session_info_path=Path("/tmp/session.json"),  # nosec B108
        sqlite_db_url="sqlite+aiosqlite:///jupiter.sqlite",
        alembic_ini_path=Path("alembic.ini"),
        alembic_migrations_path=Path("migrations"),
        auth_token_secret="a-secret",  # nosec B106
    )
    assert loaded == [Path("src/cli/Config.project")]


def test_the_help_says_what_the_app_is_and_its_version() -> None:
    global_properties = make_global_properties()
    app = SimpleNamespace(_global_properties=global_properties)

    assert JupiterCliAppForm.help_description.fget(app) == (  # type: ignore[attr-defined]
        global_properties.description
    )
    assert JupiterCliAppForm.help_version.fget(app) == (  # type: ignore[attr-defined]
        f"{global_properties.description} {global_properties.version}"
    )
