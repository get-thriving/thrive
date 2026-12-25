"""Tests for the name of the Algolia index of entities."""

from jupiter.core.common.sub.search.impl.algolia.index_name import (
    algolia_entities_index_name,
)
from jupiter.core.env import Env
from jupiter.core.universe import Universe


def test_an_index_is_named_after_its_universe_and_environment() -> None:
    """So the environments of one Algolia app do not share it."""
    assert (
        algolia_entities_index_name(Universe("thrive"), Env.STAGING)
        == "thrive-staging-entities"
    )
