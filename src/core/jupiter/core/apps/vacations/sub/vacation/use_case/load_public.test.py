"""Tests for loading a published vacation, as anyone."""

import pytest
from jupiter.core.apps.vacations.sub.vacation.use_case.archive import (
    VacationArchiveArgs,
    VacationArchiveUseCase,
)
from jupiter.core.apps.vacations.sub.vacation.use_case.load_public import (
    VacationLoadPublicArgs,
    VacationLoadPublicUseCase,
)
from jupiter.core.apps.vacations.testing.builders import a_vacation, vacation_link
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


async def test_a_published_vacation_is_loaded_by_anyone(world: World) -> None:
    """With what hangs off it, but no access status, as no one is asking."""
    created = await a_vacation(world)
    link = vacation_link(created.new_vacation)
    await dress_up(world, link)
    published = await publish_entity(world, link, activate=True)

    result = await world.execute(
        VacationLoadPublicUseCase,
        VacationLoadPublicArgs(external_id=published.external_id),
        as_user=AS_GUEST,
    )

    assert result.vacation.ref_id == created.new_vacation.ref_id
    assert result.time_event_block == created.new_time_event_block
    assert result.note is not None
    assert [str(contact.name) for contact in result.contacts] == ["Grace"]
    assert result.owner.ref_id == world.user_ref_id
    assert result.access_status is None
    assert result.publish_entity is not None
    assert result.publish_entity.ref_id == published.ref_id


async def test_a_draft_is_not_loaded(world: World) -> None:
    """Only one that was made live."""
    created = await a_vacation(world)
    draft = await publish_entity(world, vacation_link(created.new_vacation))

    with pytest.raises(InputValidationError, match="not active"):
        await world.execute(
            VacationLoadPublicUseCase,
            VacationLoadPublicArgs(external_id=draft.external_id),
            as_user=AS_GUEST,
        )


async def test_something_else_published_is_not_loaded(world: World) -> None:
    """A published chore is not a vacation."""
    published = await publish_entity(world, activate=True)

    with pytest.raises(InputValidationError, match="does not refer to a vacation"):
        await world.execute(
            VacationLoadPublicUseCase,
            VacationLoadPublicArgs(external_id=published.external_id),
            as_user=AS_GUEST,
        )


async def test_an_archived_vacation_is_not_loaded(world: World) -> None:
    """Archiving it takes it away from the public."""
    created = await a_vacation(world)
    published = await publish_entity(
        world, vacation_link(created.new_vacation), activate=True
    )
    await world.execute(
        VacationArchiveUseCase, VacationArchiveArgs(ref_id=created.new_vacation.ref_id)
    )

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            VacationLoadPublicUseCase,
            VacationLoadPublicArgs(external_id=published.external_id),
            as_user=AS_GUEST,
        )


async def test_one_published_from_another_workspace_is_not_loaded(
    world: World,
) -> None:
    """Whatever the publishing says, only the workspace's own is shown."""

    async def theirs(u: EntityId) -> EntityLink:
        return vacation_link((await a_vacation(world, as_user=u)).new_vacation)

    published = await published_from_another_workspace(world, theirs)

    with pytest.raises(InputValidationError, match="does not refer to a workspace"):
        await world.execute(
            VacationLoadPublicUseCase,
            VacationLoadPublicArgs(external_id=published.external_id),
            as_user=AS_GUEST,
        )
