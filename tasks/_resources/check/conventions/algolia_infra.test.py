"""The Algolia index, as Terraform sets it up, is the one the code searches."""

import re
from pathlib import Path

import pytest
from jupiter.core.common.sub.search.impl.algolia.index_name import (
    algolia_entities_index_name,
)
from jupiter.core.common.sub.search.impl.algolia.index_settings import (
    ALGOLIA_ENTITIES_INDEX_SETTINGS,
)
from jupiter.core.env import Env
from jupiter.core.universe import Universe

INFRA = Path(__file__).parents[4] / "infra"

# The name of each setting, in the code and in Terraform.
_SETTINGS = [
    ("searchableAttributes", "searchable_attributes"),
    ("attributesForFaceting", "attributes_for_faceting"),
    ("attributesToRetrieve", "attributes_to_retrieve"),
    ("numericAttributesForFiltering", "numeric_attributes_for_filtering"),
    ("attributesToHighlight", "attributes_to_highlight"),
    ("attributesToSnippet", "attributes_to_snippet"),
]


def _entities_index() -> str:
    terraform = (INFRA / "terraform.tf").read_text()
    found = re.search(
        r'resource "algolia_index" "entities" \{(.*?)\n\}\n', terraform, re.DOTALL
    )
    assert found is not None
    return found.group(1)


def _terraform_list(body: str, name: str) -> list[str]:
    found = re.search(rf"\b{name} = \[(.*?)\]", body, re.DOTALL)
    assert found is not None, name
    return re.findall(r'"([^"]*)"', found.group(1))


@pytest.mark.parametrize(("in_code", "in_terraform"), _SETTINGS)
def test_the_index_settings_are_those_terraform_sets(
    in_code: str, in_terraform: str
) -> None:
    """The app applies them on first use, Terraform when it deploys."""
    assert (
        _terraform_list(_entities_index(), in_terraform)
        == ALGOLIA_ENTITIES_INDEX_SETTINGS[in_code]
    )


def test_every_index_setting_is_in_terraform() -> None:
    """None is set by the app alone."""
    assert sorted(ALGOLIA_ENTITIES_INDEX_SETTINGS) == sorted(
        in_code for in_code, _ in _SETTINGS
    )


def test_the_index_is_named_as_terraform_names_it() -> None:
    """By universe and environment."""
    terraform = (INFRA / "terraform.tf").read_text()

    assert 'key => "${spec.universe}-${spec.environment}-entities"' in terraform
    assert (
        algolia_entities_index_name(Universe("thrive"), Env.PRODUCTION)
        == "thrive-production-entities"
    )
