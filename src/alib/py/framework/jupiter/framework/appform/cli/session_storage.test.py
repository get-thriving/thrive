"""Tests for where the CLI keeps who is signed in."""

import json
from pathlib import Path

import pytest
from jupiter.framework.appform.cli.session_storage import (
    SessionInfo,
    SessionInfoNotFoundError,
    SessionStorage,
)
from jupiter.framework.auth.auth_token_ext import AuthTokenExt
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.testing import sample

_TOKEN = "a.b.c"  # nosec B105 - not a real token


@pytest.fixture()
def storage(tmp_path: Path) -> SessionStorage:
    """A session storage in a directory of its own."""
    return SessionStorage(
        tmp_path / "session.json",
        ModuleExplorerRealmCodecRegistry.build_from_module_root(sample),
    )


def test_a_stored_session_is_loaded_again(storage: SessionStorage) -> None:
    """What is stored is what is loaded."""
    storage.store(SessionInfo(AuthTokenExt(_TOKEN)))

    assert storage.load() == SessionInfo(AuthTokenExt(_TOKEN))
    assert storage.load_optional() == SessionInfo(AuthTokenExt(_TOKEN))


def test_a_session_is_stored_as_readable_json(
    storage: SessionStorage, tmp_path: Path
) -> None:
    """The token, under its name."""
    storage.store(SessionInfo(AuthTokenExt(_TOKEN)))

    stored = json.loads((tmp_path / "session.json").read_text())
    assert stored == {"auth_token_ext": _TOKEN}


def test_no_session_is_an_error_to_load_and_nothing_to_load_optionally(
    storage: SessionStorage,
) -> None:
    """With nothing stored, there is no one signed in."""
    assert storage.load_optional() is None
    with pytest.raises(SessionInfoNotFoundError):
        storage.load()


@pytest.mark.parametrize(
    "content", ["{}", "not json", "[1, 2]", '{"auth_token_ext": 3}', "7"]
)
def test_a_session_file_that_cannot_be_read_is_no_session(
    storage: SessionStorage, tmp_path: Path, content: str
) -> None:
    """A broken or foreign file is as good as none, and the user signs in again."""
    (tmp_path / "session.json").write_text(content)

    assert storage.load_optional() is None
    with pytest.raises(SessionInfoNotFoundError):
        storage.load()


def test_a_cleared_session_is_gone(storage: SessionStorage) -> None:
    """Signing out forgets the token."""
    storage.store(SessionInfo(AuthTokenExt(_TOKEN)))

    storage.clear()

    assert storage.load_optional() is None


def test_clearing_no_session_is_fine(storage: SessionStorage) -> None:
    """Signing out twice is not an error."""
    storage.clear()

    assert storage.load_optional() is None
