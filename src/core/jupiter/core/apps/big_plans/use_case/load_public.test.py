"""Tests for loading a published big plan, as anyone."""

import pytest
from jupiter.core.apps.big_plans.testing.builders import (
    a_big_plan,
    a_dressed_up_big_plan,
    big_plan_link,
)
from jupiter.core.apps.big_plans.use_case.archive import (
    BigPlanArchiveArgs,
    BigPlanArchiveUseCase,
)
from jupiter.core.apps.big_plans.use_case.load_public import (
    BigPlanLoadPublicArgs,
    BigPlanLoadPublicUseCase,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.common.sub.inbox_tasks.testing.builders import a_big_plan_task
from jupiter.core.common.sub.publish.sub.entity.external_id import PublishExternalId
from jupiter.core.common.sub.publish.sub.entity.root import PublishEntity
from jupiter.core.common.sub.publish.testing.builders import (
    publish_entity,
    published_from_another_workspace,
)
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def _load(
    world: World, external_id: PublishExternalId, offset: int | None = None
) -> object:
    return await world.execute(
        BigPlanLoadPublicUseCase,
        BigPlanLoadPublicArgs(
            external_id=external_id, inbox_task_retrieve_offset=offset
        ),
        as_user=AS_GUEST,
    )


async def _published(world: World) -> PublishEntity:
    async with world.uow() as uow:
        (published,) = await uow.get_for(PublishEntity).find_all_generic(
            parent_ref_id=None, allow_archived=False
        )
    return published


async def test_a_published_big_plan_is_loaded_by_anyone(world: World) -> None:
    """With its tasks a page at a time, but not its publishing or anyone's access."""
    big_plan, milestone = await a_dressed_up_big_plan(world)
    await a_big_plan_task(world, big_plan)
    await a_big_plan_task(world, big_plan)
    published = await _published(world)

    result = await world.execute(
        BigPlanLoadPublicUseCase,
        BigPlanLoadPublicArgs(
            external_id=published.external_id, inbox_task_retrieve_offset=None
        ),
        as_user=AS_GUEST,
    )
    second_page = await world.execute(
        BigPlanLoadPublicUseCase,
        BigPlanLoadPublicArgs(
            external_id=published.external_id, inbox_task_retrieve_offset=1
        ),
        as_user=AS_GUEST,
    )

    assert result.big_plan.ref_id == big_plan.ref_id
    assert result.milestones == [milestone]
    assert len(result.inbox_tasks) == 2
    assert result.inbox_tasks_total_cnt == 2
    assert len(second_page.inbox_tasks) == 1
    assert result.publish_entity is None
    assert result.access_status is None


async def test_a_negative_offset_is_refused(world: World) -> None:
    """There is no page before the first."""
    await a_dressed_up_big_plan(world)
    published = await _published(world)

    with pytest.raises(InputValidationError, match="inbox_task_retrieve_offset"):
        await _load(world, published.external_id, -1)


async def test_a_draft_is_not_loaded(world: World) -> None:
    """Only one that was made live."""
    big_plan = await a_big_plan(world)
    draft = await publish_entity(world, big_plan_link(big_plan))

    with pytest.raises(InputValidationError, match="not active"):
        await _load(world, draft.external_id)


async def test_something_else_published_is_not_loaded(world: World) -> None:
    """A published chore is not a big plan."""
    published = await publish_entity(world, activate=True)

    with pytest.raises(InputValidationError, match="does not refer to a big plan"):
        await _load(world, published.external_id)


async def test_an_archived_big_plan_is_not_loaded(world: World) -> None:
    """Archiving it takes it away from the public."""
    big_plan = await a_big_plan(world)
    published = await publish_entity(world, big_plan_link(big_plan), activate=True)
    await world.execute(
        BigPlanArchiveUseCase, BigPlanArchiveArgs(ref_id=big_plan.ref_id)
    )

    with pytest.raises((EntityNotFoundError, InputValidationError)):
        await _load(world, published.external_id)


async def test_only_the_owner_publishes_a_big_plan(world: World) -> None:
    """A writer cannot put it before the public."""
    bob = await another_user(world)
    big_plan = await a_big_plan(world)
    await invite(world, big_plan_link(big_plan), bob, level=AccessLevel.WRITER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await publish_entity(world, big_plan_link(big_plan), activate=True, as_user=bob)


async def test_one_published_from_another_workspace_is_not_loaded(
    world: World,
) -> None:
    """Whatever the publishing says, only the workspace's own is shown."""

    async def theirs(u: EntityId) -> EntityLink:
        return big_plan_link(await a_big_plan(world, as_user=u))

    published = await published_from_another_workspace(world, theirs)

    with pytest.raises(InputValidationError, match="does not refer to a workspace"):
        await _load(world, published.external_id)
