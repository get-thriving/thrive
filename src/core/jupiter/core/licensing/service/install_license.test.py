"""Tests for putting a verified license in force."""

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.claims import LicenseClaims
from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.grace_days import LicenseGraceDays
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.license import License, LicenseRepository
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.service.install_license import InstallLicenseService
from jupiter.core.licensing.source import LicenseSource
from jupiter.core.licensing.status import LicenseStatus
from jupiter.core.licensing.testing.builders import DEV_LICENSE_KID, dev_token
from jupiter.core.licensing.verified_license import VerifiedLicense
from jupiter.core.testing.world import World
from jupiter.framework.base.entity_id import EntityId


def _verified(
    world: World,
    holder_kind: LicenseHolderKind,
    *,
    start_days: int = 0,
    end_days: int = 365,
    holder_user_ref_id: EntityId | None = None,
) -> VerifiedLicense:
    now = world.time.get_current_time()
    user = holder_kind == LicenseHolderKind.USER
    claims = LicenseClaims(
        jti=LicenseJti.new_jti(),
        channel=LicenseChannel.HOSTED if user else LicenseChannel.SELF_HOSTED,
        holder_kind=holder_kind,
        holder_user_ref_id=(holder_user_ref_id or world.user_ref_id) if user else None,
        seats=LicenseSeats(1 if user else 5),
        starts_at=now.add_minutes(start_days * 24 * 60),
        ends_at=now.add_minutes(end_days * 24 * 60),
        grace_days=LicenseGraceDays(15),
        licensee_name=None,
        licensee_email=None,
    )
    return VerifiedLicense(token=dev_token(claims), kid=DEV_LICENSE_KID, claims=claims)


async def _domain(world: World, user_ref_id: EntityId | None = None) -> EntityId:
    async with world.uow() as uow:
        domain = await uow.get_for(LicenseDomain).load_by_parent(
            user_ref_id or world.user_ref_id
        )
    return domain.ref_id


async def _install(
    world: World, domain_ref_id: EntityId, verified: VerifiedLicense
) -> License:
    async with world.uow() as uow:
        return await InstallLicenseService().do_it(
            world.domain_context(), uow, domain_ref_id, verified, LicenseSource.STRIPE
        )


async def _statuses(world: World, kind: LicenseHolderKind) -> dict[str, LicenseStatus]:
    async with world.uow() as uow:
        licenses = await uow.get(LicenseRepository).find_all_for_holder(kind)
    return {str(lic.source): lic.status for lic in licenses}


async def test_a_license_is_installed_as_it_says(world: World) -> None:
    """What was verified becomes an active license under the domain."""
    verified = _verified(world, LicenseHolderKind.USER)
    domain_ref_id = await _domain(world)

    installed = await _install(world, domain_ref_id, verified)

    assert installed.license_domain.ref_id == domain_ref_id
    assert installed.source == LicenseSource.STRIPE
    assert installed.status == LicenseStatus.ACTIVE
    assert installed.jti == verified.claims.jti
    assert installed.token == verified.token
    assert installed.kid == DEV_LICENSE_KID
    assert (installed.starts_at, installed.ends_at) == (
        verified.claims.starts_at,
        verified.claims.ends_at,
    )


async def test_a_users_license_supersedes_only_their_own(world: World) -> None:
    """Ada's paid license replaces Ada's trial, not Grace's, nor the instance's."""
    grace_ref_id, _ = await world.sign_up(EmailAddress("grace@example.com"))

    await _install(
        world, await _domain(world), _verified(world, LicenseHolderKind.USER)
    )

    async with world.uow() as uow:
        licenses = uow.get(LicenseRepository)
        adas = await licenses.find_all_for_holder(
            LicenseHolderKind.USER, await _domain(world)
        )
        graces = await licenses.find_all_for_holder(
            LicenseHolderKind.USER, await _domain(world, grace_ref_id)
        )
    assert {(str(lic.source), lic.status) for lic in adas} == {
        ("stripe", LicenseStatus.ACTIVE),
        ("initial", LicenseStatus.SUPERSEDED),
    }
    assert [lic.status for lic in graces] == [LicenseStatus.ACTIVE]
    assert await _statuses(world, LicenseHolderKind.INSTANCE) == {
        "initial": LicenseStatus.ACTIVE
    }


async def test_an_instance_license_supersedes_the_instances_wherever_it_sits(
    world: World,
) -> None:
    """Uploaded by another admin, it still replaces the instance's trial."""
    grace_ref_id, _ = await world.sign_up(EmailAddress("grace@example.com"))

    await _install(
        world,
        await _domain(world, grace_ref_id),
        _verified(world, LicenseHolderKind.INSTANCE),
    )

    assert await _statuses(world, LicenseHolderKind.INSTANCE) == {
        "stripe": LicenseStatus.ACTIVE,
        "initial": LicenseStatus.SUPERSEDED,
    }


async def test_a_license_that_starts_later_waits(world: World) -> None:
    """A renewal does not take over before its period."""
    await _install(
        world,
        await _domain(world),
        _verified(world, LicenseHolderKind.USER, start_days=10, end_days=400),
    )

    assert await _statuses(world, LicenseHolderKind.USER) == {
        "stripe": LicenseStatus.ACTIVE,
        "initial": LicenseStatus.ACTIVE,
    }


async def test_a_license_that_ends_sooner_takes_nothing_away(world: World) -> None:
    """An older file that runs shorter leaves the longer one in force."""
    domain_ref_id = await _domain(world)
    longer = await _install(
        world, domain_ref_id, _verified(world, LicenseHolderKind.USER, end_days=365)
    )

    shorter = await _install(
        world, domain_ref_id, _verified(world, LicenseHolderKind.USER, end_days=5)
    )

    async with world.uow() as uow:
        licenses = uow.get(LicenseRepository)
        assert (await licenses.load_by_id(longer.ref_id)).status == LicenseStatus.ACTIVE
        assert (await licenses.load_by_id(shorter.ref_id)).status == (
            LicenseStatus.ACTIVE
        )
