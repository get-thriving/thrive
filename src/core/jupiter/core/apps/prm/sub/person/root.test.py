"""Tests for a person."""

from jupiter.core.apps.prm.sub.person.root import Person
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_gen_params import RecurringTaskGenParams
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.apps.prm.sub.person.synced_state import PersonSyncedState
from jupiter.core.common.scheduling_params import (
    SchedulingParams,
    build_scheduling_params,
)
from jupiter.core.common.sub.contacts.sub.contact.name import ContactName
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


_GRACE = ContactName("Grace Hopper")


def _weekly() -> RecurringTaskGenParams:
    return RecurringTaskGenParams(
        period=RecurringTaskPeriod.WEEKLY,
        eisen=Eisen.REGULAR,
        difficulty=Difficulty.EASY,
        actionable_from_day=None,
        actionable_from_month=None,
        due_at_day=None,
        due_at_month=None,
        skip_rule=None,
    )


def test_a_person_is_made_in_a_prm() -> None:
    """With how to catch up with them, and two days to prepare a birthday."""
    person = Person.new_person(
        make_domain_context(),
        prm_ref_id=EntityId("3"),
        contact_name=_GRACE,
        catch_up_params=_weekly(),
        scheduling_params=build_scheduling_params(None, None, None),
    )

    assert person.prm.ref_id == EntityId("3")
    assert person.catch_up_params == _weekly()
    assert person.preparation_days_cnt_for_birthday == 2


def test_a_person_is_updated_or_kept_as_they_were() -> None:
    """The catch up can be dropped."""
    person = Person.new_person(
        make_domain_context(),
        prm_ref_id=EntityId("3"),
        contact_name=_GRACE,
        catch_up_params=_weekly(),
        scheduling_params=build_scheduling_params(None, None, None),
    )

    dropped = person.update(
        make_domain_context(),
        contact_name=_GRACE,
        catch_up_params=UpdateAction.change_to(None),
        scheduling_params=UpdateAction.change_to(SchedulingParams.not_schedulable()),
    )
    kept = person.update(
        make_domain_context(),
        contact_name=_GRACE,
        catch_up_params=UpdateAction.do_nothing(),
        scheduling_params=UpdateAction.do_nothing(),
    )

    assert dropped.catch_up_params is None
    assert dropped.scheduling_params == SchedulingParams.not_schedulable()
    assert kept.catch_up_params == _weekly()
    assert kept.scheduling_params == person.scheduling_params


def _grace() -> Person:
    return Person.new_person(
        make_domain_context(),
        prm_ref_id=EntityId("3"),
        contact_name=_GRACE,
        catch_up_params=_weekly(),
        scheduling_params=build_scheduling_params(None, None, None),
    )


def _monthly() -> RecurringTaskGenParams:
    return RecurringTaskGenParams(
        period=RecurringTaskPeriod.MONTHLY,
        eisen=Eisen.REGULAR,
        difficulty=Difficulty.EASY,
        actionable_from_day=None,
        actionable_from_month=None,
        due_at_day=None,
        due_at_month=None,
        skip_rule=None,
    )


def _update(person: Person, name: ContactName, **changes: object) -> Person:
    return person.update(
        make_domain_context(),
        contact_name=name,
        catch_up_params=(
            UpdateAction.change_to(changes["catch_up_params"])  # type: ignore[arg-type]
            if "catch_up_params" in changes
            else UpdateAction.do_nothing()
        ),
        scheduling_params=(
            UpdateAction.change_to(SchedulingParams.not_schedulable())
            if changes.get("scheduling")
            else UpdateAction.do_nothing()
        ),
    )


def test_a_new_person_is_in_sync_with_its_tasks() -> None:
    """Its first tasks are made from what it is."""
    person = _grace()

    assert person.synced.name == _GRACE
    assert person.synced.catch_up_params == _weekly()
    assert not person.is_sync_pending


def test_a_rename_or_new_catch_up_leaves_it_pending() -> None:
    """From the first change, until it is back as it was."""
    person = _grace()

    renamed = _update(person, ContactName("Grace Murray"))
    monthly = _update(renamed, ContactName("Grace Murray"), catch_up_params=_monthly())
    back = _update(monthly, _GRACE, catch_up_params=_weekly())

    assert renamed.is_sync_pending
    assert monthly.sync_pending_since == renamed.sync_pending_since
    assert not back.is_sync_pending


def test_its_scheduling_is_not_on_its_tasks() -> None:
    """So a change to it leaves the person in sync."""
    assert not _update(_grace(), _GRACE, scheduling=True).is_sync_pending


def test_marking_it_synced_takes_what_it_is_now() -> None:
    """Under the contact's name; and once in sync it is kept as it is."""
    person = _update(_grace(), _GRACE, catch_up_params=None)

    synced = person.mark_synced(make_domain_context(), _GRACE)

    assert not synced.is_sync_pending
    assert synced.synced.catch_up_params is None
    assert synced.mark_synced(make_domain_context(), _GRACE) is synced
    renamed_elsewhere = synced.mark_synced(
        make_domain_context(), ContactName("Grace Murray")
    )
    assert renamed_elsewhere.synced.name == ContactName("Grace Murray")


def test_a_synced_state_is_the_same_whenever_it_was_taken() -> None:
    """Only the name and the catch up count."""
    taken = PersonSyncedState(
        name=_GRACE,
        catch_up_params=_weekly(),
        synced_time=Timestamp.from_unix_timestamp(1767225600),
    )
    later = PersonSyncedState(
        name=_GRACE,
        catch_up_params=_weekly(),
        synced_time=Timestamp.from_unix_timestamp(1780272000),
    )

    assert taken.same_values_as(later)
    assert not taken.same_values_as(
        PersonSyncedState(
            name=_GRACE, catch_up_params=None, synced_time=taken.synced_time
        )
    )
