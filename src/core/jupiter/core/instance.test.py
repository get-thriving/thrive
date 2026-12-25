"""Tests for the name of a Thrive instance."""

import pytest
from jupiter.core.instance import Instance
from jupiter.core.testing.codecs import read, stored, stored_and_read_back
from jupiter.framework.errors import InputValidationError


def test_goes_to_the_database_and_back() -> None:
    """Stored as its name."""
    instance = Instance("Main")

    assert stored(instance) == "Main"
    assert stored_and_read_back(instance) == instance
    assert str(instance) == "Main"


def test_only_main_is_the_main_instance() -> None:
    """By its exact name."""
    assert Instance("Main").is_main()
    assert not Instance("main").is_main()
    assert not Instance("feature--x").is_main()


def test_one_to_fill_is_named_after_the_branch() -> None:
    """A branch's slashes would not do in a name, so they become `--`."""
    assert Instance.new_or_generate("TO-FILL", "feature/a/b") == Instance(
        "feature--a--b"
    )


def test_one_given_keeps_its_name() -> None:
    """Whatever the branch."""
    assert Instance.new_or_generate("Main", "feature/a") == Instance("Main")


@pytest.mark.parametrize("raw", ["", "   "])
def test_an_empty_name_is_refused(raw: str) -> None:
    """An instance has a name."""
    with pytest.raises(InputValidationError, match="non-empty"):
        read(Instance, raw)


def test_can_be_a_key() -> None:
    """Instances are hashable, to key what is per instance."""
    assert {Instance("Main"): 1}[Instance("Main")] == 1
