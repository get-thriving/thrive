"""Tests for the update action for a field."""

import pytest
from hypothesis import given
from hypothesis import strategies as st
from jupiter.framework.update_action import UpdateAction


@given(current=st.integers(), new=st.integers())
def test_or_else_gives_the_new_value_when_it_changes(current: int, new: int) -> None:
    """A change wins over what was there."""
    assert UpdateAction.change_to(new).or_else(current) == new


@given(current=st.integers())
def test_or_else_keeps_the_value_when_nothing_changes(current: int) -> None:
    """Doing nothing keeps what was there."""
    assert UpdateAction[int].do_nothing().or_else(current) == current


def test_changing_to_none_is_a_change() -> None:
    """`None` is a value like any other, it clears a field."""
    action = UpdateAction[int | None].change_to(None)

    assert action.should_change
    assert action.or_else(3) is None


def test_test_checks_only_a_present_value() -> None:
    """With no value, the check fails without running."""
    calls: list[int] = []

    def _is_positive(value: int) -> bool:
        calls.append(value)
        return value > 0

    assert UpdateAction.change_to(2).test(_is_positive)
    assert not UpdateAction.change_to(-2).test(_is_positive)
    assert not UpdateAction[int].do_nothing().test(_is_positive)
    assert calls == [2, -2]


@given(value=st.integers())
def test_transform_maps_a_present_value(value: int) -> None:
    """The change carries the transformed value."""
    action = UpdateAction.change_to(value).transform(str)

    assert action.just_the_value == str(value)


def test_transform_leaves_nothing_as_nothing() -> None:
    """Nothing to transform, nothing to do."""
    action = UpdateAction[int].do_nothing().transform(str)

    assert not action.should_change


def test_just_the_value_refuses_when_there_is_none() -> None:
    """Asking for an absent value is a bug in the caller."""
    with pytest.raises(Exception, match="not there"):
        _ = UpdateAction[int].do_nothing().just_the_value


@pytest.mark.parametrize(
    ("action", "text"),
    [
        (UpdateAction.change_to("x"), "UpdateAction.change_to('x')"),
        (UpdateAction[str].do_nothing(), "UpdateAction.do_nothing()"),
    ],
)
def test_reads_as_the_code_that_made_it(action: UpdateAction[str], text: str) -> None:
    """Its repr is the call that builds it."""
    assert repr(action) == text
