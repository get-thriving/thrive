"""Tests for exchanging an API key for an auth token."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.env import Env
from jupiter.core.machine_access.key_secret_plain import KeySecretPlain
from jupiter.core.machine_access.sub.api_key.api_key_external import APIKeyExternal
from jupiter.core.machine_access.sub.api_key.root import InvalidAPIKeyError
from jupiter.core.machine_access.sub.api_key.use_case.archive import (
    APIKeyArchiveArgs,
    APIKeyArchiveUseCase,
)
from jupiter.core.machine_access.sub.api_key.use_case.exchange import (
    APIKeyExchangeArgs,
    APIKeyExchangeUseCase,
)
from jupiter.core.machine_access.testing.builders import create_api_key
from jupiter.core.testing.world import AS_GUEST, World
from jupiter.framework.base.entity_id import EntityId


async def _exchange(world: World, external: APIKeyExternal) -> EntityId:
    result = await world.execute(
        APIKeyExchangeUseCase,
        APIKeyExchangeArgs(api_key_external=external),
        as_user=AS_GUEST,
    )
    token = world.verify_auth_token(result.auth_token_ext)
    assert token.expiration_time == token.issue_time.add_minutes(_LIFETIME_MINUTES)
    return token.user_ref_id


_LIFETIME_MINUTES = 1


async def test_a_key_is_exchanged_for_a_token_of_its_owner(world: World) -> None:
    """Whoever holds the key acts as the user who made it, for a short while."""
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    mine = await create_api_key(world)
    theirs = await create_api_key(world, as_user=other_user)

    assert await _exchange(world, mine) == world.user_ref_id
    assert await _exchange(world, theirs) == other_user


async def test_a_key_of_another_deployment_is_refused(world: World) -> None:
    """A key says which environment it was made in."""
    external = await create_api_key(world)
    elsewhere = Env.PRODUCTION if external.env != Env.PRODUCTION else Env.LOCAL

    with pytest.raises(InvalidAPIKeyError, match="environment"):
        await _exchange(
            world,
            APIKeyExternal(
                env=elsewhere, ref_id=external.ref_id, secret=external.secret
            ),
        )


async def test_a_wrong_secret_is_refused(world: World) -> None:
    """The id alone is not enough."""
    external = await create_api_key(world)

    with pytest.raises(InvalidAPIKeyError):
        await _exchange(
            world,
            APIKeyExternal(
                env=external.env,
                ref_id=external.ref_id,
                secret=KeySecretPlain.generate(),
            ),
        )


async def test_an_unknown_key_is_refused(world: World) -> None:
    """There is nothing behind it."""
    external = await create_api_key(world)

    with pytest.raises(InvalidAPIKeyError, match="not found"):
        await _exchange(
            world,
            APIKeyExternal(
                env=external.env, ref_id=EntityId("9999"), secret=external.secret
            ),
        )


async def test_an_archived_key_is_refused(world: World) -> None:
    """Archiving a key is how the user takes it back."""
    external = await create_api_key(world)
    await world.execute(APIKeyArchiveUseCase, APIKeyArchiveArgs(ref_id=external.ref_id))

    with pytest.raises(InvalidAPIKeyError, match="not found"):
        await _exchange(world, external)
