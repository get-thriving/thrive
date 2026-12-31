"""Tests for making a published entity public."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.publish.sub.entity.root import (
    EntityIsAlreadyActiveError,
    PublishEntity,
)
from jupiter.core.common.sub.publish.sub.entity.status import PublishEntityStatus
from jupiter.core.common.sub.publish.sub.entity.use_case.activate import (
    PublishEntityActivateArgs,
    PublishEntityActivateUseCase,
)
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.testing.world import World


async def test_a_draft_is_made_public(world: World) -> None:
    """And stored."""
    entity = await publish_entity(world)

    await world.execute(
        PublishEntityActivateUseCase, PublishEntityActivateArgs(ref_id=entity.ref_id)
    )

    async with world.uow() as uow:
        stored = await uow.get_for(PublishEntity).load_by_id(entity.ref_id)
    assert stored.status is PublishEntityStatus.ACTIVE


async def test_an_active_entity_is_not_activated_again(world: World) -> None:
    """It is public already."""
    entity = await publish_entity(world, activate=True)

    with pytest.raises(EntityIsAlreadyActiveError):
        await world.execute(
            PublishEntityActivateUseCase,
            PublishEntityActivateArgs(ref_id=entity.ref_id),
        )


async def test_another_user_cannot_make_mine_public(world: World) -> None:
    """Only its owner can."""
    entity = await publish_entity(world)
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            PublishEntityActivateUseCase,
            PublishEntityActivateArgs(ref_id=entity.ref_id),
            as_user=bob,
        )
