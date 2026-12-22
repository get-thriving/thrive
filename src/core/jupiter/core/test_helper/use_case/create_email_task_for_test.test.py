"""Tests for a test making an email task, as if one had been pushed."""

import pytest
from jupiter.core.env import Env
from jupiter.core.push_integrations.sub.email.task import EmailTask
from jupiter.core.push_integrations.testing.builders import with_push_integrations
from jupiter.core.test_helper.use_case.create_email_task_for_test import (
    CreateEmailTaskForTestArgs,
    CreateEmailTaskForTestUseCase,
)
from jupiter.core.testing.world import World
from jupiter.framework.use_case import UnavailableForContextError


async def test_an_email_task_is_made_with_its_subject(world: World) -> None:
    """From a stand-in sender, and owned by the user."""
    await with_push_integrations(world)

    result = await world.execute(
        CreateEmailTaskForTestUseCase, CreateEmailTaskForTestArgs(subject="Hello")
    )

    task = result.new_email_task
    assert task.subject == "Hello"
    assert str(task.from_address) == "sender@example.com"
    assert task.has_generated_task is False
    async with world.uow() as uow:
        stored = await uow.get_for(EmailTask).load_by_id(task.ref_id)
    assert stored.subject == "Hello"


async def test_is_refused_where_email_tasks_are_off(world: World) -> None:
    """As they are in every workspace to begin with."""
    with pytest.raises(UnavailableForContextError):
        await world.execute(
            CreateEmailTaskForTestUseCase, CreateEmailTaskForTestArgs(subject="Hi")
        )


def test_is_not_in_production() -> None:
    """It is for tests."""
    assert CreateEmailTaskForTestUseCase.get_excluded_globally() == [Env.PRODUCTION]
