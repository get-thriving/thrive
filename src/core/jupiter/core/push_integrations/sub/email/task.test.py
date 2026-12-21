"""Tests for the email task entity."""

import pytest
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.scheduling_params import SchedulingParams
from jupiter.core.common.timezone import Timezone
from jupiter.core.push_integrations.extra_info import PushGenerationExtraInfo
from jupiter.core.push_integrations.sub.email.task import EmailTask
from jupiter.core.push_integrations.sub.email.user_name import EmailUserName
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.errors import InputValidationError
from jupiter.framework.update_action import UpdateAction


def _extra_info() -> PushGenerationExtraInfo:
    return PushGenerationExtraInfo(
        timezone=Timezone("Europe/London"),
        name=None,
        status=None,
        eisen=Eisen.REGULAR,
        difficulty=Difficulty.EASY,
        actionable_date=None,
        due_date=None,
    )


def _task() -> EmailTask:
    return EmailTask.new_email_task(
        make_domain_context(),
        email_task_collection_ref_id=EntityId("1"),
        from_address=EmailAddress("ada@example.com"),
        from_name=EmailUserName("Ada"),
        to_address=EmailAddress("bob@example.com"),
        subject="Lunch on Friday?",
        body="Are you free?",
        generation_extra_info=_extra_info(),
        scheduling_params=SchedulingParams.default(),
    )


def test_a_new_task_is_named_for_who_wrote_and_what_about() -> None:
    """And it has no inbox task yet."""
    task = _task()

    assert str(task.name) == (
        "Respond to message from Ada <ada@example.com> about Lunch on Friday?"
    )
    assert not task.has_generated_task


def test_an_update_changes_only_what_is_given() -> None:
    """The rest stays."""
    task = _task()

    updated = task.update(
        make_domain_context(),
        from_address=UpdateAction.do_nothing(),
        from_name=UpdateAction.do_nothing(),
        to_address=UpdateAction.do_nothing(),
        subject=UpdateAction.change_to("Dinner instead?"),
        body=UpdateAction.do_nothing(),
        generation_extra_info=UpdateAction.do_nothing(),
        scheduling_params=UpdateAction.do_nothing(),
    )

    assert updated.subject == "Dinner instead?"
    assert updated.body == "Are you free?"
    assert updated.from_name == task.from_name
    assert updated.generation_extra_info == task.generation_extra_info


def test_a_task_is_used_for_generation_once() -> None:
    """A second time is refused."""
    used = _task().mark_as_used_for_generation(make_domain_context())

    assert used.has_generated_task
    with pytest.raises(InputValidationError):
        used.mark_as_used_for_generation(make_domain_context())
