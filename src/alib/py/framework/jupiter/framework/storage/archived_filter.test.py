"""Tests for the filter on archived rows."""

import pytest
from jupiter.framework.storage.archived_filter import archived_filter
from jupiter.framework.value import EnumValue, enum_value
from sqlalchemy import (
    Boolean,
    Column,
    Integer,
    MetaData,
    String,
    Table,
    create_engine,
    insert,
    select,
)


@enum_value
class _Reason(EnumValue):
    USER = "user"
    GC = "gc"
    CLEANUP = "cleanup"


_METADATA = MetaData()
_ROWS = Table(
    "rows",
    _METADATA,
    Column("ref_id", Integer, primary_key=True),
    Column("archived", Boolean, nullable=False),
    Column("archival_reason", String, nullable=True),
)


def _kept(allow_archived: bool | _Reason | list[_Reason]) -> list[int]:
    engine = create_engine("sqlite://")
    _METADATA.create_all(engine)
    with engine.begin() as connection:
        connection.execute(
            insert(_ROWS),
            [
                {"ref_id": 1, "archived": False, "archival_reason": None},
                {"ref_id": 2, "archived": True, "archival_reason": "user"},
                {"ref_id": 3, "archived": True, "archival_reason": "gc"},
                {"ref_id": 4, "archived": True, "archival_reason": "cleanup"},
            ],
        )
        query = select(_ROWS.c.ref_id).where(archived_filter(_ROWS, allow_archived))
        return sorted(row.ref_id for row in connection.execute(query))


@pytest.mark.parametrize(
    ("allow_archived", "kept"),
    [
        (True, [1, 2, 3, 4]),
        (False, [1]),
        (_Reason.GC, [1, 3]),
        ([_Reason.USER, _Reason.CLEANUP], [1, 2, 4]),
        ([], [1]),
    ],
    ids=["all", "live", "one-reason", "some-reasons", "no-reasons"],
)
def test_lets_through_the_live_rows_and_what_is_allowed(
    allow_archived: bool | _Reason | list[_Reason], kept: list[int]
) -> None:
    """Live rows always pass; archived ones when all are, or their reason is."""
    assert _kept(allow_archived) == kept
