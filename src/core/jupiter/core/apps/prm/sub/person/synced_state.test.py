"""Tests for what a person's tasks were last generated from."""

from jupiter.core.apps.prm.sub.person.synced_state import PersonSyncedState
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.framework.base.timestamp import Timestamp


def test_the_name_tells_two_states_apart() -> None:
    """And the time they were taken does not."""
    taken = PersonSyncedState(
        name=ContactName("Grace Hopper"),
        catch_up_params=None,
        synced_time=Timestamp.from_unix_timestamp(1767225600),
    )

    assert taken.same_values_as(
        PersonSyncedState(
            name=ContactName("Grace Hopper"),
            catch_up_params=None,
            synced_time=Timestamp.from_unix_timestamp(1780272000),
        )
    )
    assert not taken.same_values_as(
        PersonSyncedState(
            name=ContactName("Grace Murray"),
            catch_up_params=None,
            synced_time=taken.synced_time,
        )
    )
