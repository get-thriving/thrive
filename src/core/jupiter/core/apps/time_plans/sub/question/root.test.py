"""Tests for a question asked when writing time plans."""

from jupiter.core.apps.time_plans.sub.question.root import TimePlanQuestion
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.update_action import UpdateAction


def _question() -> TimePlanQuestion:
    return TimePlanQuestion.new_time_plan_question(
        make_domain_context(),
        time_plan_domain_ref_id=EntityId("1"),
        name=EntityName("What went well?"),
        period=RecurringTaskPeriod.WEEKLY,
    )


def test_a_question_is_asked_for_the_plans_of_one_period() -> None:
    """In the time plan settings of a workspace."""
    question = _question()

    assert question.time_plan_domain.ref_id == EntityId("1")
    assert str(question.name) == "What went well?"
    assert question.period == RecurringTaskPeriod.WEEKLY


def test_only_the_wording_of_a_question_changes() -> None:
    """Its period stays."""
    question = _question()

    reworded = question.update(
        make_domain_context(), name=UpdateAction.change_to(EntityName("What next?"))
    )
    same = question.update(make_domain_context(), name=UpdateAction.do_nothing())

    assert str(reworded.name) == "What next?"
    assert reworded.period == RecurringTaskPeriod.WEEKLY
    assert same.name == question.name
