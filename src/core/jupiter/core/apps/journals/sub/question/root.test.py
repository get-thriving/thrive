"""Tests for a standard journal question."""

from jupiter.core.apps.journals.sub.question.root import JournalQuestion
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME
from jupiter.framework.update_action import UpdateAction


def test_a_question_is_asked_in_the_journals_of_a_period() -> None:
    """It belongs to the journal settings, and can be renamed but not moved."""
    question = JournalQuestion.new_journal_question(
        make_domain_context(),
        journal_collection_ref_id=EntityId("1"),
        name=EntityName("What went well?"),
        period=RecurringTaskPeriod.WEEKLY,
    )

    renamed = question.update(
        make_domain_context(at=DEFAULT_TEST_TIME.add_minutes(5)),
        name=UpdateAction.change_to(EntityName("What did I learn?")),
    )
    kept = renamed.update(
        make_domain_context(at=DEFAULT_TEST_TIME.add_minutes(6)),
        name=UpdateAction.do_nothing(),
    )

    assert question.journal_collection.ref_id == EntityId("1")
    assert question.period == RecurringTaskPeriod.WEEKLY
    assert renamed.name == EntityName("What did I learn?")
    assert renamed.period == RecurringTaskPeriod.WEEKLY
    assert kept.name == renamed.name
