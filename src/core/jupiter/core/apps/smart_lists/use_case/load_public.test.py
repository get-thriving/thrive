"""Tests for loading a published smart list, as anyone."""

import pytest
from jupiter.core.apps.smart_lists.testing.builders import (
    a_smart_list,
    a_smart_list_item,
    smart_list_item_link,
    smart_list_link,
)
from jupiter.core.apps.smart_lists.use_case.archive import (
    SmartListArchiveArgs,
    SmartListArchiveUseCase,
)
from jupiter.core.apps.smart_lists.use_case.load_public import (
    SmartListLoadPublicArgs,
    SmartListLoadPublicUseCase,
)
from jupiter.core.common.sub.publish.sub.entity.root import PublishEntity
from jupiter.core.common.sub.publish.testing.builders import (
    publish_entity,
    published_from_another_workspace,
)
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_link import EntityLink
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def _a_published_list(world: World) -> PublishEntity:
    smart_list = await a_smart_list(world)
    item = await a_smart_list_item(world, smart_list.ref_id)
    await dress_up(world, smart_list_item_link(item))
    return await publish_entity(world, smart_list_link(smart_list), activate=True)


async def test_a_published_smart_list_is_loaded_by_anyone(world: World) -> None:
    """With its items' tags and notes by default, but not its publishing."""
    published = await _a_published_list(world)

    result = await world.execute(
        SmartListLoadPublicUseCase,
        SmartListLoadPublicArgs(
            external_id=published.external_id, include_item_tags_and_notes=None
        ),
        as_user=AS_GUEST,
    )

    assert result.smart_list.ref_id == published.owner.ref_id
    assert len(result.smart_list_items) == 1
    assert result.smart_list_item_notes is not None
    assert len(result.smart_list_item_notes) == 1
    assert result.publish_entity is None
    assert result.access_status is None
    assert result.owner.ref_id == world.user_ref_id


async def test_the_items_tags_and_notes_can_be_left_out(world: World) -> None:
    """Asking for them not to come is heard."""
    published = await _a_published_list(world)

    result = await world.execute(
        SmartListLoadPublicUseCase,
        SmartListLoadPublicArgs(
            external_id=published.external_id, include_item_tags_and_notes=False
        ),
        as_user=AS_GUEST,
    )

    assert result.smart_list_item_notes is None
    assert result.smart_list_item_generic_tags is None


async def test_a_draft_is_not_loaded(world: World) -> None:
    """Only one that was made live."""
    smart_list = await a_smart_list(world)
    draft = await publish_entity(world, smart_list_link(smart_list))

    with pytest.raises(InputValidationError, match="not active"):
        await world.execute(
            SmartListLoadPublicUseCase,
            SmartListLoadPublicArgs(
                external_id=draft.external_id, include_item_tags_and_notes=None
            ),
            as_user=AS_GUEST,
        )


async def test_something_else_published_is_not_loaded(world: World) -> None:
    """A published chore is not a smart list."""
    published = await publish_entity(world, activate=True)

    with pytest.raises(InputValidationError, match="does not refer to a smart list"):
        await world.execute(
            SmartListLoadPublicUseCase,
            SmartListLoadPublicArgs(
                external_id=published.external_id, include_item_tags_and_notes=None
            ),
            as_user=AS_GUEST,
        )


async def test_an_archived_smart_list_is_not_loaded(world: World) -> None:
    """Archiving it takes it away from the public."""
    smart_list = await a_smart_list(world)
    published = await publish_entity(world, smart_list_link(smart_list), activate=True)
    await world.execute(
        SmartListArchiveUseCase, SmartListArchiveArgs(ref_id=smart_list.ref_id)
    )

    with pytest.raises((EntityNotFoundError, InputValidationError)):
        await world.execute(
            SmartListLoadPublicUseCase,
            SmartListLoadPublicArgs(
                external_id=published.external_id, include_item_tags_and_notes=None
            ),
            as_user=AS_GUEST,
        )


async def test_one_published_from_another_workspace_is_not_loaded(
    world: World,
) -> None:
    """Whatever the publishing says, only the workspace's own is shown."""

    async def theirs(u: EntityId) -> EntityLink:
        return smart_list_link(await a_smart_list(world, as_user=u))

    published = await published_from_another_workspace(world, theirs)

    with pytest.raises(InputValidationError, match="does not refer to a workspace"):
        await world.execute(
            SmartListLoadPublicUseCase,
            SmartListLoadPublicArgs(
                external_id=published.external_id,
                include_item_tags_and_notes=False,
            ),
            as_user=AS_GUEST,
        )
