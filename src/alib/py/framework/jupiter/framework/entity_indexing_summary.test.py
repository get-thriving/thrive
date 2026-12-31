"""Tests for the summary of an entity that bulk work goes by."""

from jupiter.framework import entity_indexing_summary
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.entity_indexing_summary import EntityIndexingSummary
from jupiter.framework.realm.realm import DatabaseRealm
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.testing import sample
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME


def test_a_summary_goes_to_the_database_and_back() -> None:
    """Its id, when it last changed, and whether it is archived."""
    codecs = ModuleExplorerRealmCodecRegistry.build_from_module_root(
        sample, entity_indexing_summary
    )
    summary = EntityIndexingSummary(
        ref_id=EntityId("3"), last_modified_time=DEFAULT_TEST_TIME, archived=True
    )

    encoded = codecs.get_encoder(EntityIndexingSummary, DatabaseRealm).encode(summary)
    decoded = codecs.get_decoder(EntityIndexingSummary, DatabaseRealm).decode(encoded)

    assert decoded == summary
