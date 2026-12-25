"""Tests for updating an API key."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.machine_access.sub.api_key.name import APIKeyName
from jupiter.core.machine_access.sub.api_key.root import APIKey
from jupiter.core.machine_access.sub.api_key.use_case.update import (
    APIKeyUpdateArgs,
    APIKeyUpdateUseCase,
)
from jupiter.core.machine_access.testing.builders import create_api_key
from jupiter.core.testing.world import World
from jupiter.framework.update_action import UpdateAction


async def test_renames_the_key_and_keeps_its_secret(world: World) -> None:
    """The secret handed out still works."""
    external = await create_api_key(world, "Laptop")

    await world.execute(
        APIKeyUpdateUseCase,
        APIKeyUpdateArgs(
            ref_id=external.ref_id, name=UpdateAction.change_to(APIKeyName("Desktop"))
        ),
    )

    async with world.uow() as uow:
        key = await uow.get_for(APIKey).load_by_id(external.ref_id)
    assert key.name == APIKeyName("Desktop")
    assert key.key_hash.check_against(external.secret)


async def test_another_user_cannot_rename_it(world: World) -> None:
    """A key is private to the user who made it."""
    external = await create_api_key(world)
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            APIKeyUpdateUseCase,
            APIKeyUpdateArgs(
                ref_id=external.ref_id,
                name=UpdateAction.change_to(APIKeyName("Mine now")),
            ),
            as_user=other_user,
        )
