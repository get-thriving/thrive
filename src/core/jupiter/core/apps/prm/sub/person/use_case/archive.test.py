"""Tests for archiving a person."""

import pytest
from jupiter.core.apps.prm.sub.person.use_case.archive import (
    PersonArchiveArgs,
    PersonArchiveUseCase,
)
from jupiter.core.apps.prm.testing.builders import (
    a_person,
    an_occasion,
    load_occasion,
    load_person,
    occasion_link,
    person_link,
    regen,
    tasks_of,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.access.access_level import AccessLevel
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.access.testing.builders import another_user, invite
from jupiter.core.features import WorkspaceFeature
from jupiter.core.testing.hanging_off import dress_up, what_hangs_off
from jupiter.core.testing.world import World
from jupiter.framework.use_case import UnavailableForContextError


async def test_a_person_is_archived_with_all_they_own(world: World) -> None:
    """Their catch ups, occasions and links."""
    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.WEEKLY)
    birthday = await an_occasion(world, grace)
    await dress_up(world, person_link(grace), contact=False, publish=True)
    await regen(world, grace)

    await world.execute(PersonArchiveUseCase, PersonArchiveArgs(ref_id=grace.ref_id))

    stored = await load_person(world, grace)
    occasion = await load_occasion(world, birthday)
    assert stored is not None
    assert stored.archived
    assert occasion is not None
    assert occasion.archived
    assert all(t.archived for t in await tasks_of(world, person_link(grace)))
    assert all(t.archived for t in await tasks_of(world, occasion_link(birthday)))
    left = await what_hangs_off(world, person_link(grace))
    assert left == {
        "inbox_tasks": [True],
        "notes": [True],
        "tag_links": [True],
        "contact_links": [True],
        "location_links": [True],
        "publish_entities": [True],
    }


async def test_a_writer_archives_a_person_but_a_reader_cannot(world: World) -> None:
    """Shared with them."""
    bob = await another_user(world)
    carol = await another_user(world, "Carol", "carol@example.com")
    grace = await a_person(world)
    await invite(world, person_link(grace), bob, level=AccessLevel.WRITER)
    await invite(world, person_link(grace), carol)

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            PersonArchiveUseCase, PersonArchiveArgs(ref_id=grace.ref_id), as_user=carol
        )
    await world.execute(
        PersonArchiveUseCase, PersonArchiveArgs(ref_id=grace.ref_id), as_user=bob
    )

    stored = await load_person(world, grace)
    assert stored is not None
    assert stored.archived


async def test_the_prm_must_be_on(world: World) -> None:
    """In the workspace of the one asking."""
    grace = await a_person(world)
    await world.set_workspace_feature(WorkspaceFeature.PRM, False)

    with pytest.raises(UnavailableForContextError):
        await world.execute(
            PersonArchiveUseCase, PersonArchiveArgs(ref_id=grace.ref_id)
        )
