"""Tests for creating an API key."""

from jupiter.core.machine_access.sub.api_key.name import APIKeyName
from jupiter.core.machine_access.sub.api_key.root import APIKey
from jupiter.core.machine_access.testing.builders import (
    create_api_key,
    machine_access_domain_ref_id,
)
from jupiter.core.testing.world import World


async def test_the_key_is_handed_out_once_with_its_secret(world: World) -> None:
    """For this deployment, and the storage keeps only the hash of the secret."""
    external = await create_api_key(world, "Laptop")

    async with world.uow() as uow:
        key = await uow.get_for(APIKey).load_by_id(external.ref_id)

    assert external.env == world.global_properties.env
    assert key.name == APIKeyName("Laptop")
    assert key.machine_access_domain.ref_id == await machine_access_domain_ref_id(world)
    assert key.key_hash.check_against(external.secret)
    assert key.last_four_digits == external.secret.secret_raw[-4:]


async def test_every_key_has_its_own_secret(world: World) -> None:
    """Two keys never share one."""
    first = await create_api_key(world, "Laptop")
    second = await create_api_key(world, "Desktop")

    assert first.ref_id != second.ref_id
    assert first.secret != second.secret
