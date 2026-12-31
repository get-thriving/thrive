"""Tests for loading a published habit, as anyone."""

import pytest
from jupiter.core.apps.habits.sub.habit.use_case.archive import (
    HabitArchiveArgs,
    HabitArchiveUseCase,
)
from jupiter.core.apps.habits.sub.habit.use_case.load_public import (
    HabitLoadPublicArgs,
    HabitLoadPublicUseCase,
)
from jupiter.core.apps.habits.testing.builders import (
    a_habit,
    a_habit_stack,
    habit_link,
    habit_stack_link,
)
from jupiter.core.apps.habits.testing.dressed_up import a_dressed_up_habit
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.publish.sub.entity.external_id import PublishExternalId
from jupiter.core.common.sub.publish.sub.entity.root import PublishEntity
from jupiter.core.common.sub.publish.testing.builders import (
    publish_entity,
    published_from_another_workspace,
)
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def _load(
    world: World, external_id: PublishExternalId, offset: int | None = None
) -> object:
    return await world.execute(
        HabitLoadPublicUseCase,
        HabitLoadPublicArgs(
            external_id=external_id,
            inbox_task_retrieve_offset=offset,
            include_streak_marks_earliest_date=None,
            include_streak_marks_latest_date=None,
        ),
        as_user=AS_GUEST,
    )


async def _published(world: World) -> PublishEntity:
    async with world.uow() as uow:
        (published,) = await uow.get_for(PublishEntity).find_all_generic(
            parent_ref_id=None, allow_archived=False
        )
    return published


async def test_a_published_habit_is_loaded_by_anyone(world: World) -> None:
    """With its tasks, but not its publishing or anyone's access."""
    habit = await a_dressed_up_habit(world)
    published = await _published(world)

    result = await world.execute(
        HabitLoadPublicUseCase,
        HabitLoadPublicArgs(
            external_id=published.external_id,
            inbox_task_retrieve_offset=None,
            include_streak_marks_earliest_date=None,
            include_streak_marks_latest_date=None,
        ),
        as_user=AS_GUEST,
    )

    assert result.habit.ref_id == habit.ref_id
    assert len(result.inbox_tasks) == 1
    assert result.inbox_tasks_total_cnt == 1
    assert result.publish_entity is None
    assert result.access_status is None


async def test_a_negative_offset_is_refused(world: World) -> None:
    """There is no page before the first."""
    await a_dressed_up_habit(world)
    published = await _published(world)

    with pytest.raises(InputValidationError, match="inbox_task_retrieve_offset"):
        await _load(world, published.external_id, -1)


async def test_streak_days_that_run_backwards_are_refused(world: World) -> None:
    """The first day comes before the last."""
    await a_dressed_up_habit(world)
    published = await _published(world)

    with pytest.raises(InputValidationError, match="streak_mark"):
        await world.execute(
            HabitLoadPublicUseCase,
            HabitLoadPublicArgs(
                external_id=published.external_id,
                inbox_task_retrieve_offset=None,
                include_streak_marks_earliest_date=ADate.from_str("2026-06-10"),
                include_streak_marks_latest_date=ADate.from_str("2026-06-01"),
            ),
            as_user=AS_GUEST,
        )


async def test_a_draft_is_not_loaded(world: World) -> None:
    """Only one that was made live."""
    habit = await a_habit(world)
    draft = await publish_entity(world, habit_link(habit))

    with pytest.raises(InputValidationError, match="not active"):
        await _load(world, draft.external_id)


async def test_something_else_published_is_not_loaded(world: World) -> None:
    """A published habit stack is not a habit."""
    stack = await a_habit_stack(world)
    published = await publish_entity(world, habit_stack_link(stack), activate=True)

    with pytest.raises(InputValidationError, match="does not refer to a habit"):
        await _load(world, published.external_id)


async def test_an_archived_habit_is_not_loaded(world: World) -> None:
    """Archiving it takes it away from the public."""
    habit = await a_habit(world)
    published = await publish_entity(world, habit_link(habit), activate=True)
    await world.execute(HabitArchiveUseCase, HabitArchiveArgs(ref_id=habit.ref_id))

    with pytest.raises((EntityNotFoundError, InputValidationError)):
        await _load(world, published.external_id)


async def test_only_the_owner_publishes_a_habit(world: World) -> None:
    """A writer cannot put it before the public."""
    bob = await another_user(world)
    habit = await a_habit(world)
    await invite(world, habit_link(habit), bob, level=AccessLevel.WRITER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await publish_entity(world, habit_link(habit), activate=True, as_user=bob)


async def test_one_published_from_another_workspace_is_not_loaded(
    world: World,
) -> None:
    """Whatever the publishing says, only the workspace's own is shown."""

    async def theirs(u: EntityId) -> EntityLink:
        return habit_link(await a_habit(world, as_user=u))

    published = await published_from_another_workspace(world, theirs)

    with pytest.raises(InputValidationError, match="does not refer to a workspace"):
        await _load(world, published.external_id)
