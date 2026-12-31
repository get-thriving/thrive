"""Tests for what a registry of concepts must do."""

import pytest
from jupiter.framework.concepts.registry import ConceptNotFoundError, ConceptRegistry


def test_a_registry_finds_an_entity_by_its_name() -> None:
    """That is all it must do."""
    assert ConceptRegistry.__abstractmethods__ == {"get_entity_by_name"}


def test_an_unknown_name_is_an_error_of_its_own() -> None:
    """So a caller can tell it from anything else going wrong."""
    with pytest.raises(ConceptNotFoundError, match="Nope"):
        raise ConceptNotFoundError("Nope")
