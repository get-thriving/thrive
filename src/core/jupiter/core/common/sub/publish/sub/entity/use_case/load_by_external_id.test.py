"""Tests for loading a public entity by its external id."""

import pytest
from jupiter.core.common.sub.publish.sub.entity.external_id import PublishExternalId
from jupiter.core.common.sub.publish.sub.entity.use_case.load_by_external_id import (
    PublishEntityLoadByExternalIdArgs,
    PublishEntityLoadByExternalIdUseCase,
)
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_guest_loads_an_active_entity(world: World) -> None:
    """Anyone with the link sees it."""
    entity = await publish_entity(world, activate=True)

    result = await world.execute(
        PublishEntityLoadByExternalIdUseCase,
        PublishEntityLoadByExternalIdArgs(external_id=entity.external_id),
        as_user=AS_GUEST,
    )

    assert result.publish_entity.ref_id == entity.ref_id


async def test_a_draft_is_not_public(world: World) -> None:
    """Not even to its owner, through the public pages."""
    entity = await publish_entity(world)

    with pytest.raises(InputValidationError, match="not active"):
        await world.execute(
            PublishEntityLoadByExternalIdUseCase,
            PublishEntityLoadByExternalIdArgs(external_id=entity.external_id),
            as_user=AS_GUEST,
        )


async def test_an_unknown_external_id_is_not_found(world: World) -> None:
    """There is nothing behind it."""
    with pytest.raises(EntityNotFoundError):
        await world.execute(
            PublishEntityLoadByExternalIdUseCase,
            PublishEntityLoadByExternalIdArgs(
                external_id=PublishExternalId.new_external_id()
            ),
            as_user=AS_GUEST,
        )
