"""Tests for making an entity ready to publish."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.common.sub.publish.sub.entity.root import (
    PublishEntity,
    PublishEntityAlreadyExistsError,
)
from jupiter.core.common.sub.publish.sub.entity.status import PublishEntityStatus
from jupiter.core.common.sub.publish.testing.builders import (
    a_chore,
    publish_domain_ref_id,
    publish_entity,
)
from jupiter.core.testing.world import World


async def test_an_entity_is_made_ready_to_publish_as_a_draft(world: World) -> None:
    """In the workspace's published entities."""
    chore = await a_chore(world)

    entity = await publish_entity(world, chore)

    async with world.uow() as uow:
        stored = await uow.get_for(PublishEntity).load_by_id(entity.ref_id)
    assert stored.owner == chore
    assert stored.status is PublishEntityStatus.DRAFT
    assert stored.publish_domain.ref_id == await publish_domain_ref_id(world)


async def test_an_entity_is_published_once(world: World) -> None:
    """There is one public page for it."""
    chore = await a_chore(world)
    await publish_entity(world, chore)

    with pytest.raises(PublishEntityAlreadyExistsError):
        await publish_entity(world, chore)


async def test_another_user_cannot_publish_my_entity(world: World) -> None:
    """Only its owner can."""
    chore = await a_chore(world)
    bob, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await publish_entity(world, chore, as_user=bob)
