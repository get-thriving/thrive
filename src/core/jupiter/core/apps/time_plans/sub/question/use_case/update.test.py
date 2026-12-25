"""Tests for renaming a time plan question."""

import pytest
from jupiter.core.apps.time_plans.sub.question.use_case.update import (
    TimePlanQuestionUpdateArgs,
    TimePlanQuestionUpdateUseCase,
)
from jupiter.core.apps.time_plans.testing.builders import a_question
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.update_action import UpdateAction


def _rename(ref_id: EntityId, name: str) -> TimePlanQuestionUpdateArgs:
    return TimePlanQuestionUpdateArgs(
        ref_id=ref_id, name=UpdateAction.change_to(EntityName(name))
    )


async def test_a_question_is_renamed(world: World) -> None:
    """Its period stays."""
    question = await a_question(world)

    result = await world.execute(
        TimePlanQuestionUpdateUseCase, _rename(question.ref_id, "What was hard?")
    )

    assert str(result.updated_time_plan_question.name) == "What was hard?"
    assert result.updated_time_plan_question.period == question.period


async def test_only_the_owner_renames_their_questions(world: World) -> None:
    """Bob cannot reach Ada's."""
    bob = await another_user(world)
    question = await a_question(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            TimePlanQuestionUpdateUseCase,
            _rename(question.ref_id, "What was hard?"),
            as_user=bob,
        )
