"""Tests for loading a published entity."""

import pytest
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.publish.sub.entity.root import PublishEntity
from jupiter.core.common.sub.publish.sub.entity.use_case.load import (
    PublishEntityLoadArgs,
    PublishEntityLoadUseCase,
)
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_a_published_entity_is_loaded(world: World) -> None:
    """By its owner."""
    entity = await publish_entity(world)

    result = await world.execute(
        PublishEntityLoadUseCase,
        PublishEntityLoadArgs(ref_id=entity.ref_id, allow_archived=None),
    )

    assert result.publish_entity.ref_id == entity.ref_id
    assert result.publish_entity.external_id == entity.external_id


async def test_an_archived_one_is_loaded_only_when_asked_for(world: World) -> None:
    """Otherwise it is not found."""
    entity = await publish_entity(world)
    async with world.uow() as uow:
        await uow.get_for(PublishEntity).save(
            entity.mark_archived(world.domain_context(), JupiterArchivalReason.USER)
        )

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            PublishEntityLoadUseCase,
            PublishEntityLoadArgs(ref_id=entity.ref_id, allow_archived=False),
        )
    result = await world.execute(
        PublishEntityLoadUseCase,
        PublishEntityLoadArgs(ref_id=entity.ref_id, allow_archived=True),
    )
    assert result.publish_entity.archived


async def test_another_user_cannot_load_mine(world: World) -> None:
    """Not without the entity being shared with them."""
    entity = await publish_entity(world)
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            PublishEntityLoadUseCase,
            PublishEntityLoadArgs(ref_id=entity.ref_id, allow_archived=None),
            as_user=bob,
        )
