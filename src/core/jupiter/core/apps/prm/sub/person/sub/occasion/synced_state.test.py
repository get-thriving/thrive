"""Tests for what an occasion's tasks were last generated from."""

from jupiter.core.apps.prm.sub.person.sub.occasion.kind import OccasionKind
from jupiter.core.apps.prm.sub.person.sub.occasion.name import OccasionName
from jupiter.core.apps.prm.sub.person.sub.occasion.synced_state import (
    OccasionSyncedState,
)
from jupiter.core.common.birthday import Birthday
from jupiter.framework.base.timestamp import Timestamp


def _state(**changes: object) -> OccasionSyncedState:
    values: dict[str, object] = {
        "name": OccasionName("Birthday"),
        "kind": OccasionKind.BIRTHDAY,
        "date": Birthday.build(9, 12),
        "synced_time": Timestamp.from_unix_timestamp(1767225600),
    }
    values.update(changes)
    return OccasionSyncedState(**values)  # type: ignore[arg-type]


def test_the_name_kind_and_date_tell_two_states_apart() -> None:
    """And the time they were taken does not."""
    taken = _state()

    assert taken.same_values_as(
        _state(synced_time=Timestamp.from_unix_timestamp(1780272000))
    )
    assert not taken.same_values_as(_state(name=OccasionName("Name day")))
    assert not taken.same_values_as(_state(kind=OccasionKind.HOLIDAY))
    assert not taken.same_values_as(_state(date=Birthday.build(10, 12)))
