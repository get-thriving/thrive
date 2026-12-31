"""Tests for creating an occasion."""

import pytest
from jupiter.core.apps.prm.testing.builders import (
    a_person,
    an_occasion,
    occasion_link,
    person_link,
)
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import (
    another_user,
    invite,
    status_of,
)
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.errors import InputValidationError
from jupiter.framework.use_case import UnavailableForContextError


async def test_an_occasion_has_the_access_of_its_person(world: World) -> None:
    """So it can be tagged, and is the owner's."""
    bob = await another_user(world)
    grace = await a_person(world)
    await invite(world, person_link(grace), bob)

    birthday = await an_occasion(world, grace)
    await dress_up(world, occasion_link(birthday), contact=False, location=False)

    ada = await status_of(world, occasion_link(birthday), world.user_ref_id)
    bobs = await status_of(world, occasion_link(birthday), bob)
    assert ada is not None
    assert ada.access_level == AccessLevel.OWNER
    assert bobs is not None
    assert bobs.access_level == AccessLevel.READER
    left = await what_hangs_off(world, occasion_link(birthday))
    assert left["tag_links"] == [False]


async def test_a_writer_makes_an_occasion_the_owner_owns(world: World) -> None:
    """A reader cannot make one."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    grace = await a_person(world)
    await invite(world, person_link(grace), bob, level=AccessLevel.WRITER)
    await invite(world, person_link(grace), carol)

    birthday = await an_occasion(world, grace, as_user=bob)
    with pytest.raises(UserNotAllowedAccessToEntityError):
        await an_occasion(world, grace, "Wedding", as_user=carol)

    ada = await status_of(world, occasion_link(birthday), world.user_ref_id)
    bobs = await status_of(world, occasion_link(birthday), bob)
    assert ada is not None
    assert ada.access_level == AccessLevel.OWNER
    assert bobs is not None
    assert bobs.access_level == AccessLevel.WRITER


async def test_an_occasion_is_on_a_real_day(world: World) -> None:
    """There is no 30th of February."""
    grace = await a_person(world)

    with pytest.raises(InputValidationError, match="Feb has no day 30"):
        await an_occasion(world, grace, day=30, month=2)


async def test_the_prm_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    grace = await a_person(world)
    await world.set_workspace_feature(WorkspaceFeature.PRM, False)

    with pytest.raises(UnavailableForContextError):
        await an_occasion(world, grace)


async def test_an_occasion_made_before_its_person_is_shared_is_shared_too(
    world: World,
) -> None:
    """With the person."""
    bob = await another_user(world)
    grace = await a_person(world)
    birthday = await an_occasion(world, grace)

    await invite(world, person_link(grace), bob, level=AccessLevel.WRITER)

    bobs = await status_of(world, occasion_link(birthday), bob)
    assert bobs is not None
    assert bobs.access_level == AccessLevel.WRITER
