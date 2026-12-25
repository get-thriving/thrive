"""Tests for keeping the instance's licenses when the user they are with goes."""

import dataclasses

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.sub.access.testing.builders import another_user
from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.license import License, LicenseRepository
from jupiter.core.licensing.service.keep_instance_licenses import (
    KeepInstanceLicensesService,
)
from jupiter.core.testing.world import World
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User
from jupiter.framework.base.entity_id import EntityId


async def _domain_of(world: World, user_ref_id: EntityId) -> EntityId:
    async with world.uow() as uow:
        domain = await uow.get_for(LicenseDomain).load_by_parent(user_ref_id)
    return domain.ref_id


async def _instance_licenses(world: World) -> list[License]:
    async with world.uow() as uow:
        return await uow.get(LicenseRepository).find_all_for_holder(
            LicenseHolderKind.INSTANCE
        )


async def _keep(world: World, leaving: EntityId) -> None:
    async with world.uow() as uow:
        await KeepInstanceLicensesService().do_it(world.domain_context(), uow, leaving)


async def test_they_go_to_the_first_user_who_stays(world: World) -> None:
    """The same licenses, not new ones, so the instance's time runs on."""
    bob = await another_user(world, "Bob")
    await another_user(world, "Carol", "carol@example.com")
    [before] = await _instance_licenses(world)
    assert before.license_domain.ref_id == await _domain_of(world, world.user_ref_id)

    await _keep(world, world.user_ref_id)

    [after] = await _instance_licenses(world)
    assert after.ref_id == before.ref_id
    assert after.jti == before.jti
    assert after.ends_at == before.ends_at
    assert after.license_domain.ref_id == await _domain_of(world, bob)


async def test_an_admin_who_stays_comes_first(world: World) -> None:
    """Even one who signed up later."""
    await another_user(world, "Bob")
    carol = await another_user(world, "Carol", "carol@example.com")
    async with world.uow() as uow:
        user = await uow.get_for(User).load_by_id(carol)
        await uow.get_for(User).save(dataclasses.replace(user, role=UserRole.ADMIN))

    await _keep(world, world.user_ref_id)

    [after] = await _instance_licenses(world)
    assert after.license_domain.ref_id == await _domain_of(world, carol)


async def test_a_user_who_holds_none_moves_nothing(world: World) -> None:
    """Their own license is theirs to lose."""
    bob = await another_user(world, "Bob")
    [before] = await _instance_licenses(world)

    await _keep(world, bob)

    assert await _instance_licenses(world) == [before]


async def test_with_nobody_staying_they_stay(world: World) -> None:
    """There is no one to give them to."""
    [before] = await _instance_licenses(world)

    await _keep(world, world.user_ref_id)

    assert await _instance_licenses(world) == [before]


async def test_a_user_with_no_license_domain_moves_nothing(world: World) -> None:
    """As a user from before licensing has."""
    [before] = await _instance_licenses(world)

    await _keep(world, EntityId("999"))

    assert await _instance_licenses(world) == [before]
    assert EmailAddress("ada@example.com") == (await world.user()).email_address
