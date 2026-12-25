"""Tests for updating a smart list."""

import pytest
from jupiter.core.apps.smart_lists.name import SmartListName
from jupiter.core.apps.smart_lists.root import SmartList
from jupiter.core.apps.smart_lists.testing.builders import a_smart_list, smart_list_link
from jupiter.core.apps.smart_lists.use_case.update import (
    SmartListUpdateArgs,
    SmartListUpdateUseCase,
)
from jupiter.core.common.entity_icon import EntityIcon
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.update_action import UpdateAction


def _rename(ref_id: EntityId, name: str) -> SmartListUpdateArgs:
    return SmartListUpdateArgs(
        ref_id=ref_id,
        name=UpdateAction.change_to(SmartListName(name)),
        icon=UpdateAction.do_nothing(),
    )


async def test_a_smart_list_gets_an_icon(world: World) -> None:
    """And keeps its name."""
    smart_list = await a_smart_list(world, "Books")

    result = await world.execute(
        SmartListUpdateUseCase,
        SmartListUpdateArgs(
            ref_id=smart_list.ref_id,
            name=UpdateAction.do_nothing(),
            icon=UpdateAction.change_to(EntityIcon("📚")),
        ),
    )

    async with world.uow() as uow:
        stored = await uow.get_for(SmartList).load_by_id(smart_list.ref_id)
    assert stored == result.updated_smart_list
    assert str(stored.name) == "Books"
    assert stored.icon == EntityIcon("📚")


async def test_a_writer_renames_it_but_a_reader_cannot(world: World) -> None:
    """Changing needs writing."""
    bob = await another_user(world)
    grace = await another_user(world, "Grace", "grace@example.com")
    smart_list = await a_smart_list(world)
    await invite(world, smart_list_link(smart_list), bob, level=AccessLevel.READER)
    await invite(world, smart_list_link(smart_list), grace, level=AccessLevel.WRITER)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            SmartListUpdateUseCase, _rename(smart_list.ref_id, "Films"), as_user=bob
        )
    result = await world.execute(
        SmartListUpdateUseCase, _rename(smart_list.ref_id, "Films"), as_user=grace
    )
    assert str(result.updated_smart_list.name) == "Films"
