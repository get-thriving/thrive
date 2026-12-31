"""Tests for the trace id."""

import pytest
from jupiter.framework.base.trace_id import (
    TRACE_ID_HEADER,
    TraceId,
    TraceIdDatabaseDecoder,
    TraceIdDatabaseEncoder,
)
from jupiter.framework.realm.realm import RealmDecodingError

_A_TRACE_ID = "0b6f7a2e-5c1d-4e3f-9a8b-7c6d5e4f3a2b"


def test_new_makes_a_different_id_each_time() -> None:
    """Each user action has its own trace."""
    assert TraceId.new() != TraceId.new()


def test_the_header_name() -> None:
    """Clients and servers agree on where the trace id goes."""
    assert TRACE_ID_HEADER == "X-Jupiter-Trace-Id"


def test_from_header_or_new_keeps_a_good_id() -> None:
    """The client's trace is joined."""
    assert TraceId.from_header_or_new(_A_TRACE_ID) == TraceId(_A_TRACE_ID)


@pytest.mark.parametrize("header", [None, "", "not-a-uuid", _A_TRACE_ID + "0", "a b"])
def test_from_header_or_new_makes_one_for_a_missing_or_bad_id(
    header: str | None,
) -> None:
    """A request is not refused over its trace id."""
    trace_id = TraceId.from_header_or_new(header)

    assert trace_id.the_trace_id != header
    assert TraceIdDatabaseDecoder().decode(trace_id.the_trace_id) == trace_id


def test_the_database_codecs_round_trip() -> None:
    """An id is stored and read back as is."""
    value = TraceId(_A_TRACE_ID)

    encoded = TraceIdDatabaseEncoder().encode(value)

    assert encoded == _A_TRACE_ID
    assert TraceIdDatabaseDecoder().decode(encoded) == value


@pytest.mark.parametrize("raw", [3, "not-a-uuid"])
def test_the_database_decoder_rejects_what_is_not_a_trace_id(raw: object) -> None:
    """Only version 4 uuids and the placeholder are ids."""
    with pytest.raises(RealmDecodingError):
        TraceIdDatabaseDecoder().decode(raw)  # type: ignore[arg-type]
