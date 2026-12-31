"""Tests for what a thing is: anything a use case takes or gives."""

from typing import get_args

from jupiter.framework.concept import Concept
from jupiter.framework.primitive import Primitive
from jupiter.framework.thing import Thing
from jupiter.framework.use_case_io import UseCaseArgsBase, UseCaseResultBase


def test_a_thing_is_a_concept_a_primitive_or_a_use_cases_input_or_output() -> None:
    """The primitives are spread out among the rest."""
    assert set(get_args(Thing)) == {
        Concept,
        UseCaseArgsBase,
        UseCaseResultBase,
        *get_args(Primitive),
    }
