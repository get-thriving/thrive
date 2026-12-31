"""Tests for loading an API key."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.machine_access.sub.api_key.name import APIKeyName
from jupiter.core.machine_access.sub.api_key.use_case.archive import (
    APIKeyArchiveArgs,
    APIKeyArchiveUseCase,
)
from jupiter.core.machine_access.sub.api_key.use_case.load import (
    APIKeyLoadArgs,
    APIKeyLoadUseCase,
)
from jupiter.core.machine_access.testing.builders import create_api_key
from jupiter.core.testing.world import World
from jupiter.framework.storage.repository import EntityNotFoundError


async def test_loads_a_key_without_its_secret(world: World) -> None:
    """Its name and last four characters."""
    external = await create_api_key(world, "Laptop")

    result = await world.execute(
        APIKeyLoadUseCase, APIKeyLoadArgs(ref_id=external.ref_id, allow_archived=None)
    )

    assert result.api_key.name == APIKeyName("Laptop")
    assert result.api_key.last_four_digits == external.secret.secret_raw[-4:]


async def test_an_archived_key_only_when_asked(world: World) -> None:
    """It is not found otherwise."""
    external = await create_api_key(world)
    await world.execute(APIKeyArchiveUseCase, APIKeyArchiveArgs(ref_id=external.ref_id))

    with pytest.raises(EntityNotFoundError):
        await world.execute(
            APIKeyLoadUseCase,
            APIKeyLoadArgs(ref_id=external.ref_id, allow_archived=False),
        )
    result = await world.execute(
        APIKeyLoadUseCase, APIKeyLoadArgs(ref_id=external.ref_id, allow_archived=True)
    )
    assert result.api_key.archived


async def test_another_user_cannot_load_it(world: World) -> None:
    """A key is private to the user who made it."""
    external = await create_api_key(world)
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            APIKeyLoadUseCase,
            APIKeyLoadArgs(ref_id=external.ref_id, allow_archived=None),
            as_user=other_user,
        )
