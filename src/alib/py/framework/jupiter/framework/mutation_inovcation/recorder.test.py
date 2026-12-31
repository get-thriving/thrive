"""Tests for what a recorder of mutations must do."""

from jupiter.framework.mutation_inovcation.reader import MutationInvocationReader
from jupiter.framework.mutation_inovcation.recorder import MutationInvocationRecorder


def test_a_recorder_is_a_reader_that_also_records_and_clears() -> None:
    """Only mutations get one: they write the record, everything else reads it."""
    assert issubclass(MutationInvocationRecorder, MutationInvocationReader)
    assert MutationInvocationRecorder.__abstractmethods__ == (
        MutationInvocationReader.__abstractmethods__ | {"record", "clear_all"}
    )
