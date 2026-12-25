"""Tests for a person."""

from jupiter.core.apps.prm.sub.person.root import Person
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_gen_params import RecurringTaskGenParams
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import (
    SchedulingParams,
    build_scheduling_params,
)
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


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
        catch_up_params=_weekly(),
        scheduling_params=build_scheduling_params(None, None, None),
    )

    dropped = person.update(
        make_domain_context(),
        catch_up_params=UpdateAction.change_to(None),
        scheduling_params=UpdateAction.change_to(SchedulingParams.not_schedulable()),
    )
    kept = person.update(
        make_domain_context(),
        catch_up_params=UpdateAction.do_nothing(),
        scheduling_params=UpdateAction.do_nothing(),
    )

    assert dropped.catch_up_params is None
    assert dropped.scheduling_params == SchedulingParams.not_schedulable()
    assert kept.catch_up_params == _weekly()
    assert kept.scheduling_params == person.scheduling_params
