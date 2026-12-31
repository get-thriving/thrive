"""Tests for what can be read of the record of mutations."""

from jupiter.framework.mutation_inovcation.reader import MutationInvocationReader


def test_a_reader_finds_records_and_events_and_changes_nothing() -> None:
    """Every method is a find."""
    assert MutationInvocationReader.__abstractmethods__ == {
        "find_all_invocation_records",
        "find_all_entity_events_by_timestamp_desc",
        "find_all_entity_events_for_mutation",
        "find_all_invocation_records_by_context_str",
    }
