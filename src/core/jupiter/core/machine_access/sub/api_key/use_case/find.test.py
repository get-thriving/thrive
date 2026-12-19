"""Tests for finding API keys."""

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.machine_access.sub.api_key.use_case.archive import (
    APIKeyArchiveArgs,
    APIKeyArchiveUseCase,
)
from jupiter.core.machine_access.sub.api_key.use_case.find import (
    APIKeyFindArgs,
    APIKeyFindUseCase,
)
from jupiter.core.machine_access.testing.builders import create_api_key
from jupiter.core.testing.world import World


async def test_finds_the_users_own_keys_without_their_secrets(world: World) -> None:
    """Not those of another user."""
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")
    laptop = await create_api_key(world, "Laptop")
    desktop = await create_api_key(world, "Desktop")
    await create_api_key(world, "Theirs", as_user=other_user)

    result = await world.execute(APIKeyFindUseCase, APIKeyFindArgs(allow_archived=None))

    assert {key.ref_id for key in result.api_keys} == {laptop.ref_id, desktop.ref_id}
    assert {key.last_four_digits for key in result.api_keys} == {
        laptop.secret.secret_raw[-4:],
        desktop.secret.secret_raw[-4:],
    }


async def test_archived_keys_only_when_asked(world: World) -> None:
    """They are left out otherwise."""
    kept = await create_api_key(world, "Laptop")
    gone = await create_api_key(world, "Desktop")
    await world.execute(APIKeyArchiveUseCase, APIKeyArchiveArgs(ref_id=gone.ref_id))

    live = await world.execute(APIKeyFindUseCase, APIKeyFindArgs(allow_archived=False))
    every = await world.execute(APIKeyFindUseCase, APIKeyFindArgs(allow_archived=True))

    assert [key.ref_id for key in live.api_keys] == [kept.ref_id]
    assert {key.ref_id: key.archived for key in every.api_keys} == {
        kept.ref_id: False,
        gone.ref_id: True,
    }
