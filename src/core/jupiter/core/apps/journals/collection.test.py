"""Tests for the journal settings of a workspace."""

from typing import Any

import pytest
from jupiter.core.apps.journals.collection import JournalCollection
from jupiter.core.apps.journals.generation_approach import JournalGenerationApproach
from jupiter.core.apps.journals.root import Journal
from jupiter.core.apps.journals.sub.question.root import JournalQuestion
from jupiter.core.apps.journals.testing.builders import (
    a_journal,
    a_question,
    the_journal_collection,
)
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.scheduling_params import SchedulingParams
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction

_BOTH = JournalGenerationApproach.BOTH_JOURNAL_AND_TASK
_ONLY = JournalGenerationApproach.ONLY_JOURNAL
_NONE = JournalGenerationApproach.NONE
_WEEKLY = RecurringTaskPeriod.WEEKLY


def _new(**overrides: Any) -> JournalCollection:
    fields: dict[str, Any] = {
        "workspace_ref_id": EntityId("1"),
        "periods": {_WEEKLY},
        "generation_approach": _BOTH,
        "generation_in_advance_days": {_WEEKLY: 3},
        "writing_task_eisen": Eisen.IMPORTANT,
        "writing_task_difficulty": Difficulty.MEDIUM,
        "writing_task_scheduling_params": SchedulingParams.not_schedulable(),
        "include_aspects_in_note": False,
        "include_goals_in_note": False,
    }
    fields.update(overrides)
    return JournalCollection.new_journal_collection(make_domain_context(), **fields)


def _update(collection: JournalCollection, **changes: Any) -> JournalCollection:
    actions: dict[str, UpdateAction[Any]] = {
        field: (
            UpdateAction.change_to(changes[field])
            if field in changes
            else UpdateAction.do_nothing()
        )
        for field in (
            "periods",
            "generation_approach",
            "generation_in_advance_days",
            "writing_task_eisen",
            "writing_task_difficulty",
            "writing_task_scheduling_params",
            "include_aspects_in_note",
            "include_goals_in_note",
        )
    }
    return collection.update(make_domain_context(), **actions)


def test_journals_with_a_writing_task_are_made_ahead() -> None:
    """The writing task is a daily one, with the eisen and difficulty given."""
    collection = _new()

    assert collection.workspace.ref_id == EntityId("1")
    assert collection.generation_in_advance_days == {_WEEKLY: 3}
    assert collection.writing_task_gen_params is not None
    assert collection.writing_task_gen_params.period == RecurringTaskPeriod.DAILY
    assert collection.writing_task_gen_params.eisen == Eisen.IMPORTANT
    assert collection.writing_task_gen_params.difficulty == Difficulty.MEDIUM
    assert collection.order_of_questions == {}


def test_journals_alone_are_made_ahead_too() -> None:
    """As many days as asked, as when the approach is changed to it later."""
    collection = _new(
        generation_approach=_ONLY,
        writing_task_eisen=None,
        writing_task_difficulty=None,
    )

    assert collection.generation_in_advance_days == {_WEEKLY: 3}
    assert collection.writing_task_gen_params is None
    assert _update(
        _new(),
        generation_approach=_ONLY,
        writing_task_eisen=None,
        writing_task_difficulty=None,
    ).generation_in_advance_days == {_WEEKLY: 3}


def test_nothing_made_takes_nothing_ahead() -> None:
    """And no writing task."""
    collection = _new(
        generation_approach=_NONE,
        generation_in_advance_days={},
        writing_task_eisen=None,
        writing_task_difficulty=None,
    )

    assert collection.generation_in_advance_days == {}
    assert collection.writing_task_gen_params is None


@pytest.mark.parametrize(
    ("approach", "fields", "message"),
    [
        (_NONE, {"generation_in_advance_days": {_WEEKLY: 3}}, "in advance days cannot"),
        (
            _NONE,
            {"generation_in_advance_days": {}, "writing_task_difficulty": None},
            "eisen cannot be set if generation approach is NONE",
        ),
        (
            _NONE,
            {"generation_in_advance_days": {}, "writing_task_eisen": None},
            "difficulty cannot be set if generation approach is NONE",
        ),
        (
            _ONLY,
            {"generation_in_advance_days": {}},
            "Each period needs its days in advance",
        ),
        (
            _ONLY,
            {"writing_task_difficulty": None},
            "eisen cannot be set if generation approach is ONLY_JOURNAL",
        ),
        (
            _ONLY,
            {"writing_task_eisen": None},
            "difficulty cannot be set if generation approach is ONLY_JOURNAL",
        ),
        (
            _BOTH,
            {"generation_in_advance_days": {}},
            "Each period needs its days in advance",
        ),
        (
            _BOTH,
            {"writing_task_eisen": None},
            "eisen must be set if generation approach is BOTH_JOURNAL_AND_TASK",
        ),
        (
            _BOTH,
            {"writing_task_difficulty": None},
            "difficulty must be set if generation approach is BOTH_JOURNAL_AND_TASK",
        ),
    ],
)
def test_an_approach_takes_only_what_it_uses(
    approach: JournalGenerationApproach, fields: dict[str, Any], message: str
) -> None:
    """Days ahead for the periods made, and a writing task's looks only with one."""
    with pytest.raises(InputValidationError, match=message):
        _new(generation_approach=approach, **fields)
    with pytest.raises(InputValidationError, match=message):
        _update(_new(), generation_approach=approach, **fields)


@pytest.mark.parametrize(
    ("period", "fine", "too_many"),
    [
        (RecurringTaskPeriod.DAILY, 1, 2),
        (RecurringTaskPeriod.WEEKLY, 7, 8),
        (RecurringTaskPeriod.MONTHLY, 30, 31),
        (RecurringTaskPeriod.QUARTERLY, 90, 91),
        (RecurringTaskPeriod.YEARLY, 365, 366),
    ],
)
def test_days_ahead_are_bounded_by_the_period(
    period: RecurringTaskPeriod, fine: int, too_many: int
) -> None:
    """At least one, and no more than the period holds."""
    made = _new(periods={period}, generation_in_advance_days={period: fine})

    assert made.generation_in_advance_days == {period: fine}
    for wrong in (too_many, 0, -1):
        with pytest.raises(InputValidationError, match="must be"):
            _new(periods={period}, generation_in_advance_days={period: wrong})


def test_an_update_changes_only_what_is_asked() -> None:
    """And a writing task's looks are kept when not given."""
    collection = _new()

    updated = _update(
        collection,
        periods={_WEEKLY, RecurringTaskPeriod.MONTHLY},
        generation_in_advance_days={_WEEKLY: 2, RecurringTaskPeriod.MONTHLY: 5},
        include_goals_in_note=True,
    )

    assert updated.periods == {_WEEKLY, RecurringTaskPeriod.MONTHLY}
    assert updated.generation_in_advance_days[RecurringTaskPeriod.MONTHLY] == 5
    assert updated.writing_task_gen_params == collection.writing_task_gen_params
    assert updated.include_goals_in_note
    assert not updated.include_aspects_in_note
    turned_off = _update(
        updated,
        generation_approach=_NONE,
        generation_in_advance_days={},
        writing_task_eisen=None,
        writing_task_difficulty=None,
    )
    assert turned_off.writing_task_gen_params is None
    with pytest.raises(InputValidationError, match="eisen must be set"):
        _update(
            turned_off,
            generation_approach=_BOTH,
            generation_in_advance_days={_WEEKLY: 2, RecurringTaskPeriod.MONTHLY: 5},
        )


def test_questions_are_kept_in_order_for_each_period() -> None:
    """Added at the end, taken out, or put in a new order."""
    collection = _new()

    collection = collection.add_question(make_domain_context(), _WEEKLY, EntityId("7"))
    collection = collection.add_question(make_domain_context(), _WEEKLY, EntityId("8"))
    collection = collection.add_question(
        make_domain_context(), RecurringTaskPeriod.DAILY, EntityId("9")
    )
    reordered = collection.reorder_questions(
        make_domain_context(), _WEEKLY, [EntityId("8"), EntityId("7")]
    )
    removed = reordered.remove_question(make_domain_context(), _WEEKLY, EntityId("8"))
    from_nothing = _new().remove_question(make_domain_context(), _WEEKLY, EntityId("8"))

    assert collection.order_of_questions[_WEEKLY] == [EntityId("7"), EntityId("8")]
    assert reordered.order_of_questions[_WEEKLY] == [EntityId("8"), EntityId("7")]
    assert removed.order_of_questions == {
        _WEEKLY: [EntityId("7")],
        RecurringTaskPeriod.DAILY: [EntityId("9")],
    }
    assert from_nothing.order_of_questions == {_WEEKLY: []}


async def test_each_workspace_has_one_holding_its_journals_and_questions(
    world: World,
) -> None:
    """It is made with the workspace, and journals and their questions go in it."""
    journal = await a_journal(world)
    question = await a_question(world)

    collection = await the_journal_collection(world)
    async with world.uow() as uow:
        journals = await uow.get_for(Journal).find_all(collection.ref_id)
        questions = await uow.get_for(JournalQuestion).find_all(collection.ref_id)

    assert [found.ref_id for found in journals] == [journal.ref_id]
    assert [found.ref_id for found in questions] == [question.ref_id]
    assert collection.order_of_questions == {_WEEKLY: [question.ref_id]}
