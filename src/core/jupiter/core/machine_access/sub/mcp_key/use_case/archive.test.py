"""Tests for archiving an MCP key."""

import pytest
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.sub.status.root import (
    UserNotAllowedAccessToEntityError,
)
from jupiter.core.machine_access.sub.mcp_key.root import MCPKey
from jupiter.core.machine_access.sub.mcp_key.use_case.archive import (
    MCPKeyArchiveArgs,
    MCPKeyArchiveUseCase,
)
from jupiter.core.machine_access.testing.builders import create_mcp_key
from jupiter.core.testing.world import World


async def test_archives_the_key(world: World) -> None:
    """It stays, archived, so the user sees what they took back."""
    external = await create_mcp_key(world)

    await world.execute(MCPKeyArchiveUseCase, MCPKeyArchiveArgs(ref_id=external.ref_id))

    async with world.uow() as uow:
        key = await uow.get_for(MCPKey).load_by_id(external.ref_id, allow_archived=True)
    assert key.archived


async def test_another_user_cannot_archive_it(world: World) -> None:
    """A key is private to the user who made it."""
    external = await create_mcp_key(world)
    other_user, _ = await world.sign_up(EmailAddress("bob@example.com"), name="Bob")

    with pytest.raises(UserNotAllowedAccessToEntityError):
        await world.execute(
            MCPKeyArchiveUseCase,
            MCPKeyArchiveArgs(ref_id=external.ref_id),
            as_user=other_user,
        )
