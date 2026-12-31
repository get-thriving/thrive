"""Tests for the Slack task entity."""

import pytest
from jupiter.core.common.difficulty import Difficulty
from jupiter.core.common.eisen import Eisen
from jupiter.core.common.scheduling_params import SchedulingParams
from jupiter.core.common.timezone import Timezone
from jupiter.core.push_integrations.extra_info import PushGenerationExtraInfo
from jupiter.core.push_integrations.sub.slack.channel_name import SlackChannelName
from jupiter.core.push_integrations.sub.slack.task import SlackTask
from jupiter.core.push_integrations.sub.slack.user_name import SlackUserName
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


_GENERAL = SlackChannelName("general")


def _task(channel: SlackChannelName | None = _GENERAL) -> SlackTask:
    return SlackTask.new_slack_task(
        make_domain_context(),
        slack_task_collection_ref_id=EntityId("1"),
        user=SlackUserName("ada"),
        channel=channel,
        message="Can you review the plan?",
        generation_extra_info=_extra_info(),
        scheduling_params=SchedulingParams.default(),
    )


def test_a_new_task_is_named_for_who_wrote_and_where() -> None:
    """A direct message has no channel."""
    assert str(_task().name) == "Respond to ada on channel general"
    assert str(_task(channel=None).name) == "Respond to ada's DM"
    assert not _task().has_generated_task


def test_an_update_changes_only_what_is_given() -> None:
    """The channel can go, for a direct message."""
    task = _task()

    updated = task.update(
        make_domain_context(),
        user=UpdateAction.do_nothing(),
        channel=UpdateAction.change_to(None),
        message=UpdateAction.change_to("Can you review the budget?"),
        generation_extra_info=UpdateAction.do_nothing(),
        scheduling_params=UpdateAction.do_nothing(),
    )

    assert updated.channel is None
    assert updated.message == "Can you review the budget?"
    assert updated.user == task.user
    assert updated.generation_extra_info == task.generation_extra_info


def test_a_task_is_used_for_generation_once() -> None:
    """A second time is refused."""
    used = _task().mark_as_used_for_generation(make_domain_context())

    assert used.has_generated_task
    with pytest.raises(InputValidationError):
        used.mark_as_used_for_generation(make_domain_context())
