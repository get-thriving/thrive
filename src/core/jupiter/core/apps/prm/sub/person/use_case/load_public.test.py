"""Tests for loading a published person, as anyone."""

import pytest
from jupiter.core.apps.prm.sub.person.use_case.archive import (
    PersonArchiveArgs,
    PersonArchiveUseCase,
)
from jupiter.core.apps.prm.sub.person.use_case.load_public import (
    PersonLoadPublicArgs,
    PersonLoadPublicUseCase,
)
from jupiter.core.apps.prm.testing.builders import (
    a_person,
    an_occasion,
    person_link,
    regen,
)
from jupiter.core.common.recurring_task_period import RecurringTaskPeriod
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_published_person_is_loaded_by_anyone(world: World) -> None:
    """With their occasions, but not their tasks, publishing or anyone's access."""
    grace = await a_person(world, catch_up_period=RecurringTaskPeriod.WEEKLY)
    await an_occasion(world, grace)
    await regen(world, grace)
    published = await publish_entity(world, person_link(grace), activate=True)

    result = await world.execute(
        PersonLoadPublicUseCase,
        PersonLoadPublicArgs(external_id=published.external_id),
        as_user=AS_GUEST,
    )

    assert result.person.ref_id == grace.ref_id
    assert [str(o.name) for o in result.occasions] == ["Birthday"]
    assert result.catch_up_tasks == []
    assert result.occasion_tasks == []
    assert result.occasion_time_event_blocks == []
    assert result.publish_entity is None
    assert result.access_status is None


async def test_a_draft_is_not_loaded(world: World) -> None:
    """Only one that was made live."""
    grace = await a_person(world)
    draft = await publish_entity(world, person_link(grace))

    with pytest.raises(InputValidationError, match="not active"):
        await world.execute(
            PersonLoadPublicUseCase,
            PersonLoadPublicArgs(external_id=draft.external_id),
            as_user=AS_GUEST,
        )


async def test_an_archived_person_is_not_loaded(world: World) -> None:
    """Archiving them takes them from the public."""
    grace = await a_person(world)
    published = await publish_entity(world, person_link(grace), activate=True)
    await world.execute(PersonArchiveUseCase, PersonArchiveArgs(ref_id=grace.ref_id))

    with pytest.raises((EntityNotFoundError, InputValidationError)):
        await world.execute(
            PersonLoadPublicUseCase,
            PersonLoadPublicArgs(external_id=published.external_id),
            as_user=AS_GUEST,
        )
