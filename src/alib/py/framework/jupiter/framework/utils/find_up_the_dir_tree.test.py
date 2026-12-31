"""Tests for finding a file in a directory or the nearest parent that has it."""

from pathlib import Path

import pytest
from jupiter.framework.utils.find_up_the_dir_tree import find_up_the_dir_tree


@pytest.fixture()
def tree(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A project with a config at its root and one in a service, run from the root."""
    (tmp_path / "Config.global").write_text("")
    service = tmp_path / "src" / "service"
    (service / "code").mkdir(parents=True)
    (service / "Config.project").write_text("")
    monkeypatch.chdir(tmp_path)
    return tmp_path


def test_the_file_in_the_directory_itself_is_found(tree: Path) -> None:
    start = tree / "src" / "service"

    assert find_up_the_dir_tree(start, "Config.project") == Path(
        "src/service/Config.project"
    )


def test_the_nearest_parent_with_the_file_has_it(tree: Path) -> None:
    """The path is relative to where the program runs."""
    start = tree / "src" / "service" / "code"

    assert find_up_the_dir_tree(start, "Config.project") == Path(
        "src/service/Config.project"
    )
    assert find_up_the_dir_tree(start, "Config.global") == Path("Config.global")


def test_a_file_no_directory_up_to_the_current_one_has_is_an_error(
    tree: Path,
) -> None:
    with pytest.raises(Exception, match="missing config file Config.secret"):
        find_up_the_dir_tree(tree / "src" / "service" / "code", "Config.secret")
