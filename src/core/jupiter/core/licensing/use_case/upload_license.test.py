"""Tests for an admin uploading a license for their instance."""

from types import SimpleNamespace
from typing import Any

import pytest
from jupiter.core.licensing.access_state import AccessState
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.claims import LicenseClaims
from jupiter.core.licensing.grace_days import LicenseGraceDays
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.invalid_license_token_error import InvalidLicenseTokenError
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.license import License
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.private_key import LicensePrivateKey
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.signing_key import LicenseSigningKey
from jupiter.core.licensing.source import LicenseSource
from jupiter.core.licensing.status import LicenseStatus
from jupiter.core.licensing.testing.sqlite_world import (
    SIGNING_KEY,
    LicensingWorld,
    days,
    licensing_mutation_context,
    licensing_use_case,
    run_in_licensing_world,
    self_hosted_claims,
    signed_token,
)
from jupiter.core.licensing.token_text import LicenseTokenText
from jupiter.core.licensing.use_case.upload_license import (
    UploadLicenseArgs,
    UploadLicenseUseCase,
)
from jupiter.core.users.root import User
from jupiter.framework.errors import InputValidationError


async def _upload(world_: LicensingWorld, admin: User, token: LicenseTokenText) -> Any:
    return await licensing_use_case(
        UploadLicenseUseCase
    )._perform_transactional_mutation(
        world_.uow,
        SimpleNamespace(),
        licensing_mutation_context(admin),
        UploadLicenseArgs(token=token),
    )


async def _instance_licenses(world_: LicensingWorld) -> list[License]:
    return await world_.licenses.find_all_for_holder(LicenseHolderKind.INSTANCE)


# An admin installs a license file on the instance.
def test_it_installs_the_license_and_the_instance_is_licensed() -> None:
    """What was signed is what is stored, under the admin who uploaded it."""
    token = signed_token(self_hosted_claims(seats=10))

    async def scenario(world_: LicensingWorld) -> tuple[Any, User, list[License]]:
        admin = await world_.user(5)
        result = await _upload(world_, admin, token)
        return result, admin, await _instance_licenses(world_)

    result, admin, stored = run_in_licensing_world(scenario)

    assert result.access.state == AccessState.LICENSED
    assert result.access.seats == LicenseSeats(10)
    assert result.access.ends_at == days(365)
    assert result.new_license.source == LicenseSource.UPLOAD
    assert result.new_license.licensee_name == LicenseeName("The Smiths")
    assert len(stored) == 1
    assert stored[0].token == token
    assert stored[0].kid == SIGNING_KEY.kid
    assert stored[0].status == LicenseStatus.ACTIVE


def test_it_replaces_the_initial_license_it_covers() -> None:
    """A license that is in force from now on takes the place of the trial."""

    async def scenario(world_: LicensingWorld) -> tuple[Any, list[License]]:
        admin = await world_.user(5)
        await world_.initial(admin, LicenseHolderKind.INSTANCE, days_ago=5)
        result = await _upload(world_, admin, signed_token(self_hosted_claims()))
        return result, await _instance_licenses(world_)

    result, stored = run_in_licensing_world(scenario)

    assert result.access.state == AccessState.LICENSED
    by_source = {installed.source: installed for installed in stored}
    assert by_source[LicenseSource.INITIAL].status == LicenseStatus.SUPERSEDED
    assert by_source[LicenseSource.UPLOAD].status == LicenseStatus.ACTIVE


def test_it_leaves_a_license_that_runs_longer() -> None:
    """An older file, that ends sooner, never takes anything away."""

    async def scenario(world_: LicensingWorld) -> tuple[Any, License, License]:
        admin = await world_.user(5)
        longer = await world_.license(admin, starts_days=-10, ends_days=700)
        result = await _upload(
            world_,
            admin,
            signed_token(self_hosted_claims(starts_days=-5, ends_days=100)),
        )
        kept = await world_.licenses.load_by_id(longer.ref_id)
        return result, longer, kept

    result, longer, kept = run_in_licensing_world(scenario)

    assert kept.status == LicenseStatus.ACTIVE
    assert result.access.ends_at == days(700)


def test_a_renewal_that_starts_later_waits() -> None:
    """Nothing is replaced until the renewal starts."""

    async def scenario(world_: LicensingWorld) -> tuple[Any, License]:
        admin = await world_.user(5)
        current = await world_.license(admin, starts_days=-10, ends_days=30)
        result = await _upload(
            world_,
            admin,
            signed_token(self_hosted_claims(starts_days=30, ends_days=395)),
        )
        return result, await world_.licenses.load_by_id(current.ref_id)

    result, current = run_in_licensing_world(scenario)

    assert current.status == LicenseStatus.ACTIVE
    assert result.access.state == AccessState.LICENSED
    assert result.access.ends_at == days(30)
    assert result.new_license.status == LicenseStatus.ACTIVE


def test_a_license_in_its_grace_period_is_accepted() -> None:
    """It has run out, but there are days of grace left, so it still works."""
    claims = self_hosted_claims(starts_days=-400, ends_days=-10, grace_days=30)

    async def scenario(world_: LicensingWorld) -> Any:
        return await _upload(world_, await world_.user(5), signed_token(claims))

    assert run_in_licensing_world(scenario).access.state == AccessState.GRACE


@pytest.mark.parametrize(
    ("what", "message"),
    [
        ("hosted", "for hosted Thrive"),
        ("again", "already uploaded"),
        ("ran-out", "ran out on"),
        ("forged", "signature"),
        ("not-a-license", "not a license"),
    ],
)
def test_it_refuses_what_it_cannot_use_and_says_why(what: str, message: str) -> None:
    """Each refusal has its own words, and stores nothing."""

    async def scenario(world_: LicensingWorld) -> int:
        admin = await world_.user(5)
        token = signed_token(self_hosted_claims())
        if what == "hosted":
            token = signed_token(
                LicenseClaims(
                    jti=LicenseJti.new_jti(),
                    channel=LicenseChannel.HOSTED,
                    holder_kind=LicenseHolderKind.USER,
                    holder_user_ref_id=admin.ref_id,
                    seats=LicenseSeats(1),
                    starts_at=days(-1),
                    ends_at=days(300),
                    grace_days=LicenseGraceDays(0),
                    licensee_name=None,
                    licensee_email=None,
                )
            )
        elif what == "again":
            await _upload(world_, admin, token)
        elif what == "ran-out":
            token = signed_token(
                self_hosted_claims(starts_days=-400, ends_days=-100, grace_days=30)
            )
        elif what == "forged":
            token = signed_token(
                self_hosted_claims(),
                LicenseSigningKey(
                    kid=SIGNING_KEY.kid, private_key=LicensePrivateKey.generate()
                ),
            )
        elif what == "not-a-license":
            token = LicenseTokenText("a.b.c")
        before = len(await _instance_licenses(world_))
        with pytest.raises(InputValidationError, match=message):
            await _upload(world_, admin, token)
        return len(await _instance_licenses(world_)) - before

    assert run_in_licensing_world(scenario) == 0


def test_a_forged_license_is_the_error_of_a_bad_token() -> None:
    """So that the client can tell a bad file from a bad request."""
    forged = signed_token(
        self_hosted_claims(),
        LicenseSigningKey(
            kid=SIGNING_KEY.kid, private_key=LicensePrivateKey.generate()
        ),
    )

    async def scenario(world_: LicensingWorld) -> None:
        await _upload(world_, await world_.user(5), forged)

    with pytest.raises(InvalidLicenseTokenError):
        run_in_licensing_world(scenario)


def test_a_machine_with_no_signing_key_trusts_no_development_license() -> None:
    """The key a license is checked against is the machine's, or none."""

    async def scenario(world_: LicensingWorld) -> None:
        admin = await world_.user(5)
        await licensing_use_case(
            UploadLicenseUseCase, key=None
        )._perform_transactional_mutation(
            world_.uow,
            SimpleNamespace(),
            licensing_mutation_context(admin),
            UploadLicenseArgs(token=signed_token(self_hosted_claims())),
        )

    with pytest.raises(InvalidLicenseTokenError, match="does not trust"):
        run_in_licensing_world(scenario)
