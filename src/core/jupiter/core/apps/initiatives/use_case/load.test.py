"""Tests for loading an initiative."""

import pytest
from jupiter.core.apps.initiatives.testing.builders import (
    an_initiative,
    initiative_link,
)
from jupiter.core.apps.initiatives.use_case.archive import (
    InitiativeArchiveArgs,
    InitiativeArchiveUseCase,
)
from jupiter.core.apps.initiatives.use_case.load import (
    InitiativeLoadArgs,
    InitiativeLoadUseCase,
)
from jupiter.core.apps.life_plan.testing.builders import (
    a_chapter,
    a_goal,
    an_aspect,
    the_root_aspect,
)
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.testing.hanging_off import dress_up
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_bare_initiative_is_loaded(world: World) -> None:
    """In the root aspect, with nothing hanging off it."""
    initiative = await an_initiative(world)

    result = await world.execute(
        InitiativeLoadUseCase,
        InitiativeLoadArgs(ref_id=initiative.ref_id, allow_archived=None),
    )

    assert result.initiative == initiative
    assert result.aspect == await the_root_aspect(world)
    assert (result.chapter, result.goal) == (None, None)
    assert (result.tags, result.contacts) == ([], [])
    assert (result.location, result.note) == (None, None)


async def test_an_initiative_is_loaded_with_what_hangs_off_it(world: World) -> None:
    """Its life plan, tags, contacts, location and note, and whose it is."""
    aspect = await an_aspect(world)
    chapter = await a_chapter(world, aspect)
    goal = await a_goal(world, aspect)
    initiative = await an_initiative(
        world,
        aspect_ref_id=aspect.ref_id,
        chapter_ref_id=chapter.ref_id,
        goal_ref_id=goal.ref_id,
    )
    await dress_up(world, initiative_link(initiative))

    result = await world.execute(
        InitiativeLoadUseCase,
        InitiativeLoadArgs(ref_id=initiative.ref_id, allow_archived=None),
    )

    assert (result.aspect, result.chapter, result.goal) == (aspect, chapter, goal)
    assert [str(tag.name) for tag in result.tags] == ["home"]
    assert [str(contact.name) for contact in result.contacts] == ["Grace"]
    assert result.location is not None
    assert result.note is not None
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is not None
    assert result.access_status.user_ref_id == world.user_ref_id


async def test_an_archived_initiative_is_loaded_only_when_asked(world: World) -> None:
    """With the note that was archived with it."""
    initiative = await an_initiative(world)
    await dress_up(world, initiative_link(initiative))
    await world.execute(
        InitiativeArchiveUseCase, InitiativeArchiveArgs(ref_id=initiative.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            InitiativeLoadUseCase,
            InitiativeLoadArgs(ref_id=initiative.ref_id, allow_archived=False),
        )
    result = await world.execute(
        InitiativeLoadUseCase,
        InitiativeLoadArgs(ref_id=initiative.ref_id, allow_archived=True),
    )

    assert result.initiative.archived
    assert result.note is not None


async def test_a_stranger_cannot_load_it(world: World) -> None:
    """It is its owner's alone."""
    bob = await another_user(world)
    initiative = await an_initiative(world)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            InitiativeLoadUseCase,
            InitiativeLoadArgs(ref_id=initiative.ref_id, allow_archived=None),
            as_user=bob,
        )
