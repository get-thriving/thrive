"""Tests for a test making a Slack task, as if one had been pushed."""

import pytest
from jupiter.core.env import Env
from jupiter.core.push_integrations.sub.slack.task import SlackTask
from jupiter.core.push_integrations.testing.builders import with_push_integrations
from jupiter.core.test_helper.use_case.create_slack_task_for_test import (
    CreateSlackTaskForTestArgs,
    CreateSlackTaskForTestUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_slack_task_is_made_with_its_message(world: World) -> None:
    """From a stand-in user and channel, and owned by the user."""
    await with_push_integrations(world)

    result = await world.execute(
        CreateSlackTaskForTestUseCase, CreateSlackTaskForTestArgs(message="Hello")
    )

    task = result.new_slack_task
    assert task.message == "Hello"
    assert str(task.channel) == "general"
    assert task.has_generated_task is False
    async with world.uow() as uow:
        stored = await uow.get_for(SlackTask).load_by_id(task.ref_id)
    assert stored.message == "Hello"


async def test_is_refused_where_slack_tasks_are_off(world: World) -> None:
    """As Slack tasks are in every workspace to begin with."""
    with pytest.raises(UnavailableForContextError):
        await world.execute(
            CreateSlackTaskForTestUseCase, CreateSlackTaskForTestArgs(message="Hi")
        )


def test_is_not_in_production() -> None:
    """It is for tests."""
    assert CreateSlackTaskForTestUseCase.get_excluded_globally() == [Env.PRODUCTION]
