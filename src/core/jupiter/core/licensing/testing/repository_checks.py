"""What the license domain and license repositories do, on each backend. See ADR 0027."""

from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.license import License, LicenseRepository
from jupiter.core.licensing.source import LicenseSource
from jupiter.core.testing.world import World


async def repositories_are(world: World, domains: type, licenses: type) -> None:
    """The storage hands out the repositories of its backend."""
    async with world.uow() as uow:
        assert isinstance(uow.get_for(LicenseDomain), domains)
        assert isinstance(uow.get_for(License), licenses)


async def a_domain_is_loaded_by_its_user(world: World) -> None:
    """Each user has one, and it is found from them."""
    async with world.uow() as uow:
        domain = await uow.get_for(LicenseDomain).load_by_parent(world.user_ref_id)
        again = await uow.get_for(LicenseDomain).load_by_id(domain.ref_id)

    assert domain.user.ref_id == world.user_ref_id
    assert again == domain


async def licenses_are_found_by_holder_and_domain(world: World) -> None:
    """The first user has their own and the instance's; a later one only their own."""
    world.time.advance(minutes=5)
    grace_ref_id, _ = await world.sign_up(EmailAddress("grace@example.com"))

    async with world.uow() as uow:
        adas_domain = await uow.get_for(LicenseDomain).load_by_parent(world.user_ref_id)
        graces_domain = await uow.get_for(LicenseDomain).load_by_parent(grace_ref_id)
        licenses = uow.get(LicenseRepository)
        all_users = await licenses.find_all_for_holder(LicenseHolderKind.USER)
        adas = await licenses.find_all_for_holder(
            LicenseHolderKind.USER, adas_domain.ref_id
        )
        instance = await licenses.find_all_for_holder(LicenseHolderKind.INSTANCE)

    assert [lic.license_domain.ref_id for lic in all_users] == [
        graces_domain.ref_id,
        adas_domain.ref_id,
    ]
    assert len(adas) == 1
    assert adas[0].source == LicenseSource.INITIAL
    assert [lic.license_domain.ref_id for lic in instance] == [adas_domain.ref_id]


async def superseded_and_archived_licenses_are_left_out(world: World) -> None:
    """`only_active` drops the superseded, and the archived are never found."""
    async with world.uow() as uow:
        licenses = uow.get(LicenseRepository)
        (user_license,) = await licenses.find_all_for_holder(LicenseHolderKind.USER)
        (instance_license,) = await licenses.find_all_for_holder(
            LicenseHolderKind.INSTANCE
        )
        await licenses.save(user_license.supersede(world.domain_context()))
        await licenses.save(
            instance_license.mark_archived(
                world.domain_context(), JupiterArchivalReason.USER
            )
        )

    async with world.uow() as uow:
        licenses = uow.get(LicenseRepository)
        any_user = await licenses.find_all_for_holder(LicenseHolderKind.USER)
        active_user = await licenses.find_all_for_holder(
            LicenseHolderKind.USER, only_active=True
        )
        instance = await licenses.find_all_for_holder(LicenseHolderKind.INSTANCE)

    assert [lic.ref_id for lic in any_user] == [user_license.ref_id]
    assert active_user == []
    assert instance == []


async def a_license_is_found_by_its_jti(world: World) -> None:
    """The jti ties an installed license to what was issued."""
    async with world.uow() as uow:
        licenses = uow.get(LicenseRepository)
        (user_license,) = await licenses.find_all_for_holder(LicenseHolderKind.USER)
        found = await licenses.find_by_jti(user_license.jti)
        unknown = await licenses.find_by_jti(LicenseJti.new_jti())

    assert found == user_license
    assert unknown is None
