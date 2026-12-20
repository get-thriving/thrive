"""What the admin domain and invite repositories do, on each backend. See ADR 0027."""

import pytest
from jupiter.core.admin.domain import AdminDomain
from jupiter.core.admin.invite import Invite, InviteNotFoundError, InviteRepository
from jupiter.core.admin.invite_external_id import InviteExternalId
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.testing.world import World


async def repositories_are(world: World, domains: type, invites: type) -> None:
    """The storage hands out the repositories of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get_for(AdminDomain), domains)
        assert isinstance(uow.get_for(Invite), invites)


async def a_domain_is_loaded_by_its_user(world: World) -> None:
    """Each user has one, and it is found from them."""
    async with world.uow() as uow:
        domain = await uow.get_for(AdminDomain).load_by_parent(world.user_ref_id)
        again = await uow.get_for(AdminDomain).load_by_id(domain.ref_id)

    assert domain.user.ref_id == world.user_ref_id
    assert again == domain


async def _an_invite(world: World) -> Invite:
    async with world.uow() as uow:
        domain = await uow.get_for(AdminDomain).load_by_parent(world.user_ref_id)
        return await uow.get_for(Invite).create(
            Invite.new_invite(
                world.domain_context(),
                admin_domain_ref_id=domain.ref_id,
                email_address=EmailAddress("bob@example.com"),
                note=None,
            )
        )


async def an_invite_is_loaded_by_its_external_id(world: World) -> None:
    """The id a link carries finds the invite."""
    invite = await _an_invite(world)

    async with world.uow() as uow:
        loaded = await uow.get(InviteRepository).load_by_external_id(invite.external_id)

    assert loaded == invite


async def an_unknown_external_id_is_not_found(world: World) -> None:
    """A made-up link finds nothing."""
    await _an_invite(world)

    async with world.uow() as uow:
        with pytest.raises(InviteNotFoundError):
            await uow.get(InviteRepository).load_by_external_id(
                InviteExternalId.new_external_id()
            )


async def a_revoked_invite_is_found_only_when_asked(world: World) -> None:
    """Archived invites hide unless the caller allows them."""
    invite = await _an_invite(world)
    async with world.uow() as uow:
        await uow.get_for(Invite).save(
            invite.mark_archived(world.domain_context(), JupiterArchivalReason.ADMIN)
        )

    async with world.uow() as uow:
        with pytest.raises(InviteNotFoundError):
            await uow.get(InviteRepository).load_by_external_id(invite.external_id)
        loaded = await uow.get(InviteRepository).load_by_external_id(
            invite.external_id, allow_archived=True
        )

    assert loaded.ref_id == invite.ref_id
    assert loaded.archived
