"""Tests for taking a published entity back to draft."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.publish.sub.entity.root import (
    EntityIsAlreadyDraftError,
    PublishEntity,
)
from jupiter.core.common.sub.publish.sub.entity.status import PublishEntityStatus
from jupiter.core.common.sub.publish.sub.entity.use_case.to_draft import (
    PublishEntityToDraftArgs,
    PublishEntityToDraftUseCase,
)
from jupiter.core.common.sub.publish.testing.builders import publish_entity
from jupiter.core.testing.world import World


async def test_an_active_entity_goes_back_to_draft(world: World) -> None:
    """It is no longer public."""
    entity = await publish_entity(world, activate=True)

    await world.execute(
        PublishEntityToDraftUseCase, PublishEntityToDraftArgs(ref_id=entity.ref_id)
    )

    async with world.uow() as uow:
        stored = await uow.get_for(PublishEntity).load_by_id(entity.ref_id)
    assert stored.status is PublishEntityStatus.DRAFT


async def test_a_draft_does_not_go_to_draft_again(world: World) -> None:
    """It is not public already."""
    entity = await publish_entity(world)

    with pytest.raises(EntityIsAlreadyDraftError):
        await world.execute(
            PublishEntityToDraftUseCase,
            PublishEntityToDraftArgs(ref_id=entity.ref_id),
        )


async def test_another_user_cannot_take_mine_back(world: World) -> None:
    """Only its owner can."""
    entity = await publish_entity(world, activate=True)
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            PublishEntityToDraftUseCase,
            PublishEntityToDraftArgs(ref_id=entity.ref_id),
            as_user=bob,
        )
