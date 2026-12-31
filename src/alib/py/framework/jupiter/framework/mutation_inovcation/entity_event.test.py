"""Tests for the record of a change to an entity."""

import dataclasses

import pytest
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.event import EventKind
from jupiter.framework.mutation_inovcation.entity_event import MutationEntityEvent


def _event() -> MutationEntityEvent:
    return MutationEntityEvent(
        entity_type="Book",
        entity_ref_id=EntityId("1"),
        entity_version=2,
        kind=EventKind.UPDATE,
        name="Renamed",
        trace_id=TraceId("aaaaaaaa-1c4e-4a5b-9d6f-0123456789ab"),
        mutation_id=MutationId("bbbbbbbb-1c4e-4a5b-9d6f-0123456789ab"),
        timestamp=Timestamp.from_components(2026, 6, 15, 9, 0),
        session_index=0,
        source="cli",
        context_str="reader:7",
        data='{"name": "Emma"}',
    )


def test_an_event_says_what_changed_when_by_whom_and_in_which_mutation() -> None:
    """Two records of the same change are the same."""
    assert _event() == _event()
    assert [f.name for f in dataclasses.fields(MutationEntityEvent)] == [
        "entity_type",
        "entity_ref_id",
        "entity_version",
        "kind",
        "name",
        "trace_id",
        "mutation_id",
        "timestamp",
        "session_index",
        "source",
        "context_str",
        "data",
    ]


def test_an_event_cannot_be_changed() -> None:
    """What happened, happened."""
    with pytest.raises(dataclasses.FrozenInstanceError):
        _event().name = "Other"  # type: ignore[misc]
