"""Tests for the settings of the Algolia index of entities.

That Terraform sets the same is a convention check, in `algolia_infra.test.py`.
"""

from jupiter.core.common.sub.search.impl.algolia.index_settings import (
    ALGOLIA_ENTITIES_INDEX_SETTINGS as SETTINGS,
)


def test_what_is_searched_is_highlighted_and_snippeted() -> None:
    """Every text a match can be in, in snippets as long as the other backends'."""
    searchable = SETTINGS["searchableAttributes"]

    assert SETTINGS["attributesToHighlight"] == searchable
    assert SETTINGS["attributesToSnippet"] == [f"{name}:64" for name in searchable]


def test_what_is_searched_and_filtered_by_time_is_retrieved() -> None:
    """A match is read back from them."""
    retrieved = set(SETTINGS["attributesToRetrieve"])

    assert set(SETTINGS["searchableAttributes"]) <= retrieved
    assert set(SETTINGS["numericAttributesForFiltering"]) <= retrieved


def test_who_sees_an_entity_is_a_filter_and_is_not_retrieved() -> None:
    """A user is not told who else sees it."""
    assert "filterOnly(visible_to)" in SETTINGS["attributesForFaceting"]
    assert "visible_to" not in SETTINGS["attributesToRetrieve"]
