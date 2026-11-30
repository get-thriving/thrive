"""Tests for the use cases that upload licenses and show the license of an instance.

They run against real repositories over an in-memory SQLite database, so that
the queries that find, replace and count are the ones that ship.
"""

import asyncio
import json
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Any, TypeVar, cast

import jupiter.core
import pytest
from jupiter.core.admin.domain import AdminDomain
from jupiter.core.admin.impl.sqlite_repository import (
    SqliteAdminDomainRepository,
    SqliteInviteRepository,
)
from jupiter.core.admin.invite import Invite
from jupiter.core.admin.service.count_seats_used import CountSeatsUsedService
from jupiter.core.admin.use_case.load_license import (
    AdminLoadLicenseArgs,
    AdminLoadLicenseUseCase,
)
from jupiter.core.admin.use_case.load_license_info import (
    AdminLoadLicenseInfoArgs,
    AdminLoadLicenseInfoUseCase,
)
from jupiter.core.archival_reason import JupiterArchivalReason
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.config import (
    JupiterGlobalProperties,
    JupiterLoggedInMutationContext,
    JupiterLoggedInReadonlyContext,
    build_trusted_public_keys,
)
from jupiter.core.env import Env
from jupiter.core.features import UserFeatureFlagsControls
from jupiter.core.hosting import Hosting
from jupiter.core.licensing.access_state import AccessState
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.claims import LicenseClaims
from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.licensing.duration_days import LicenseDurationDays
from jupiter.core.licensing.grace_days import LicenseGraceDays
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.impl.sqlite_repository import (
    SqliteLicenseDomainRepository,
    SqliteLicenseRepository,
)
from jupiter.core.licensing.invalid_license_token_error import (
    InvalidLicenseTokenError,
)
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.kid import LicenseKid
from jupiter.core.licensing.license import License, LicenseRepository
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.private_key import LicensePrivateKey
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.signing_key import LicenseSigningKey
from jupiter.core.licensing.source import LicenseSource
from jupiter.core.licensing.status import LicenseStatus
from jupiter.core.licensing.token_text import LicenseTokenText
from jupiter.core.licensing.use_case.upload_license import (
    UploadLicenseArgs,
    UploadLicenseUseCase,
)
from jupiter.core.licensing.verified_license import VerifiedLicense
from jupiter.core.test_helper.use_case.issue_manual_license import (
    IssueManualLicenseArgs,
    IssueManualLicenseUseCase,
)
from jupiter.core.users.impl.sqlite_repository import SqliteUserRepository
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User, UserRepository
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.mutation_id import MutationId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.base.trace_id import TraceId
from jupiter.framework.context import DomainContext
from jupiter.framework.errors import InputValidationError
from jupiter.framework.realm.standard import ModuleExplorerRealmCodecRegistry
from jupiter.framework.storage.repository import DomainUnitOfWork, EntityNotFoundError
from pydantic_core import to_jsonable_python
from sqlalchemy import MetaData
from sqlalchemy.ext.asyncio import create_async_engine

NOW = Timestamp.from_unix_timestamp(1_800_000_000)


def days(days: float, from_time: Timestamp = NOW) -> Timestamp:
    """The time this many days from the given time, which can be negative."""
    return from_time.add_minutes(int(days * 24 * 60))


def context_at(at: Timestamp) -> DomainContext:
    return DomainContext(
        trace_id=TraceId.new(),
        mutation_id=MutationId.new(),
        event_source="test",
        action_timestamp=at,
        _context_str="test",
    )


@dataclass
class World:
    """A database with the repositories licensing needs."""

    uow: DomainUnitOfWork
    users: SqliteUserRepository
    domains: SqliteLicenseDomainRepository
    licenses: SqliteLicenseRepository
    admin_domains: SqliteAdminDomainRepository
    invites: SqliteInviteRepository
    _serial: int = 0

    async def user(
        self,
        created_days_ago: float,
        *,
        archived: bool = False,
        app_store_review: bool = False,
    ) -> User:
        """A user, who signed up some days before the test's now, with a domain."""
        self._serial += 1
        ctx = context_at(days(-created_days_ago))
        if app_store_review:
            user = User.new_app_store_review_user(
                ctx=ctx,
                role=UserRole.STANDARD,
                email_address=EmailAddress(f"user{self._serial}@example.com"),
                name=UserName("Ada"),
                feature_flag_controls=UserFeatureFlagsControls(controls={}),
            )
        else:
            user = User.new_standard_user_local(
                ctx=ctx,
                role=UserRole.STANDARD,
                email_address=EmailAddress(f"user{self._serial}@example.com"),
                name=UserName("Ada"),
                feature_flag_controls=UserFeatureFlagsControls(controls={}),
                feature_flags={},
                verified=True,
            )
        user = await self.users.create(user)
        await self.domains.create(
            LicenseDomain.new_license_domain(ctx=ctx, user_ref_id=user.ref_id)
        )
        if archived:
            user = await self.users.save(
                user.mark_archived(context_at(NOW), JupiterArchivalReason.USER)
            )
        return user

    async def license(
        self,
        owner: User,
        *,
        holder_kind: LicenseHolderKind = LicenseHolderKind.INSTANCE,
        starts_days: float = -10,
        ends_days: float = 355,
        grace_days: int = 30,
        seats: int = 5,
        installed_days_ago: float = 10,
        licensee: str | None = "The Smiths",
    ) -> License:
        """Install a license under the owner's license domain."""
        domain = await self.domains.load_by_parent(owner.ref_id)
        hosted = holder_kind == LicenseHolderKind.USER
        return await self.licenses.create(
            License.new_license(
                ctx=context_at(days(-installed_days_ago)),
                license_domain_ref_id=domain.ref_id,
                holder_kind=holder_kind,
                channel=(
                    LicenseChannel.HOSTED if hosted else LicenseChannel.SELF_HOSTED
                ),
                source=LicenseSource.MANUAL,
                seats=LicenseSeats(seats),
                starts_at=days(starts_days),
                ends_at=days(ends_days),
                grace_days=LicenseGraceDays(grace_days),
                token=LicenseTokenText("header.payload.signature"),
                jti=LicenseJti.new_jti(),
                kid=LicenseKid("dev-1"),
                licensee_name=None if licensee is None else LicenseeName(licensee),
                licensee_email=None,
            )
        )

    async def initial(
        self, owner: User, holder_kind: LicenseHolderKind, days_ago: float
    ) -> License:
        """Give the owner's license domain the license it starts with."""
        domain = await self.domains.load_by_parent(owner.ref_id)
        return await self.licenses.create(
            License.new_initial_license(
                ctx=context_at(days(-days_ago)),
                license_domain_ref_id=domain.ref_id,
                holder_kind=holder_kind,
            )
        )

    async def invite(
        self, owner: User, email: str, *, invited_days_ago: float = 1
    ) -> Invite:
        """A pending invite, from the owner, who becomes an admin here."""
        try:
            domain = await self.admin_domains.load_by_parent(owner.ref_id)
        except EntityNotFoundError:
            domain = await self.admin_domains.create(
                AdminDomain.new_admin_domain(
                    ctx=context_at(days(-invited_days_ago)), user_ref_id=owner.ref_id
                )
            )
        return await self.invites.create(
            Invite.new_invite(
                ctx=context_at(days(-invited_days_ago)),
                admin_domain_ref_id=domain.ref_id,
                email_address=EmailAddress(email),
                note=None,
            )
        )

    async def supersede(self, lic: License) -> License:
        """Mark a license as superseded."""
        return await self.licenses.save(lic.supersede(context_at(NOW)))

    async def revoke(self, lic: License) -> License:
        """Mark a license as revoked."""
        return await self.licenses.save(lic.revoke(context_at(NOW)))


@asynccontextmanager
async def world() -> AsyncIterator[World]:
    # As the engines that ship do, so that events with timestamps can be stored.
    engine = create_async_engine(
        "sqlite+aiosqlite://",
        json_serializer=lambda *a, **kw: json.dumps(to_jsonable_python(*a, **kw)),
    )
    registry = ModuleExplorerRealmCodecRegistry.build_from_module_root(jupiter.core)
    metadata = MetaData()
    async with engine.begin() as connection:
        users = SqliteUserRepository(registry, connection, metadata)
        domains = SqliteLicenseDomainRepository(registry, connection, metadata)
        licenses = SqliteLicenseRepository(registry, connection, metadata)
        admin_domains = SqliteAdminDomainRepository(registry, connection, metadata)
        invites = SqliteInviteRepository(registry, connection, metadata)
        await connection.run_sync(metadata.create_all)
        by_type: dict[Any, Any] = {
            UserRepository: users,
            LicenseRepository: licenses,
        }
        by_entity: dict[Any, Any] = {
            LicenseDomain: domains,
            AdminDomain: admin_domains,
            Invite: invites,
            License: licenses,
            User: users,
        }
        uow = cast(
            DomainUnitOfWork,
            SimpleNamespace(
                get=lambda repo_type: by_type[repo_type],
                get_for=lambda entity_type: by_entity[entity_type],
            ),
        )
        yield World(uow, users, domains, licenses, admin_domains, invites)
    await engine.dispose()


_T = TypeVar("_T")

# What the machine signs with in these tests, made up for them.
_KEY = LicenseSigningKey(
    kid=LicenseKid("dev-1"), private_key=LicensePrivateKey.generate()
)


def _use_case(
    cls: Any,
    hosting: Hosting = Hosting.SELF_HOSTED,
    key: LicenseSigningKey | None = _KEY,
) -> Any:
    """A use case with only the parts the tests need."""
    the_use_case = object.__new__(cls)
    the_use_case._global_properties = SimpleNamespace(
        env=Env.LOCAL,
        hosting=hosting,
        license_signing_key=key,
        trusted_public_keys=build_trusted_public_keys(Env.LOCAL, key),
    )
    the_use_case._time_provider = SimpleNamespace(get_current_time=lambda: NOW)
    return the_use_case


def _mutation_context(user: User) -> JupiterLoggedInMutationContext:
    return JupiterLoggedInMutationContext(
        domain_context=context_at(NOW),
        auth_token=SimpleNamespace(),  # type: ignore[arg-type]
        user=user,
        workspace=SimpleNamespace(),  # type: ignore[arg-type]
    )


def _readonly_context(user: User) -> JupiterLoggedInReadonlyContext:
    return JupiterLoggedInReadonlyContext(
        auth_token=SimpleNamespace(),  # type: ignore[arg-type]
        user=user,
        workspace=SimpleNamespace(),  # type: ignore[arg-type]
    )


def _run(scenario: Callable[[World], Awaitable[_T]]) -> _T:
    async def go() -> _T:
        async with world() as the_world:
            return await scenario(the_world)

    return asyncio.run(go())


def _claims(
    *,
    seats: int = 10,
    starts_days: float = 0,
    ends_days: float = 365,
    grace_days: int = 30,
) -> LicenseClaims:
    return LicenseClaims(
        jti=LicenseJti.new_jti(),
        channel=LicenseChannel.SELF_HOSTED,
        holder_kind=LicenseHolderKind.INSTANCE,
        holder_user_ref_id=None,
        seats=LicenseSeats(seats),
        starts_at=days(starts_days),
        ends_at=days(ends_days),
        grace_days=LicenseGraceDays(grace_days),
        licensee_name=LicenseeName("The Smiths"),
        licensee_email=EmailAddress("smith@example.com"),
    )


def _token(claims: LicenseClaims, key: LicenseSigningKey = _KEY) -> LicenseTokenText:
    return LicenseTokenText.from_claims(claims, key)


async def _upload(world_: World, admin: User, token: LicenseTokenText) -> Any:
    return await _use_case(UploadLicenseUseCase)._perform_transactional_mutation(
        world_.uow,
        SimpleNamespace(),
        _mutation_context(admin),
        UploadLicenseArgs(token=token),
    )


async def _instance_licenses(world_: World) -> list[License]:
    return await world_.licenses.find_all_for_holder(LicenseHolderKind.INSTANCE)


class TestUploadLicense:
    """An admin installs a license file on the instance."""

    def test_it_installs_the_license_and_the_instance_is_licensed(self) -> None:
        """What was signed is what is stored, under the admin who uploaded it."""
        token = _token(_claims(seats=10))

        async def scenario(world_: World) -> tuple[Any, User, list[License]]:
            admin = await world_.user(5)
            result = await _upload(world_, admin, token)
            return result, admin, await _instance_licenses(world_)

        result, admin, stored = _run(scenario)

        assert result.access.state == AccessState.LICENSED
        assert result.access.seats == LicenseSeats(10)
        assert result.access.ends_at == days(365)
        assert result.new_license.source == LicenseSource.UPLOAD
        assert result.new_license.licensee_name == LicenseeName("The Smiths")
        assert len(stored) == 1
        assert stored[0].token == token
        assert stored[0].kid == _KEY.kid
        assert stored[0].status == LicenseStatus.ACTIVE

    def test_it_replaces_the_initial_license_it_covers(self) -> None:
        """A license that is in force from now on takes the place of the trial."""

        async def scenario(world_: World) -> tuple[Any, list[License]]:
            admin = await world_.user(5)
            await world_.initial(admin, LicenseHolderKind.INSTANCE, days_ago=5)
            result = await _upload(world_, admin, _token(_claims()))
            return result, await _instance_licenses(world_)

        result, stored = _run(scenario)

        assert result.access.state == AccessState.LICENSED
        by_source = {installed.source: installed for installed in stored}
        assert by_source[LicenseSource.INITIAL].status == LicenseStatus.SUPERSEDED
        assert by_source[LicenseSource.UPLOAD].status == LicenseStatus.ACTIVE

    def test_it_leaves_a_license_that_runs_longer(self) -> None:
        """An older file, that ends sooner, never takes anything away."""

        async def scenario(world_: World) -> tuple[Any, License, License]:
            admin = await world_.user(5)
            longer = await world_.license(admin, starts_days=-10, ends_days=700)
            result = await _upload(
                world_, admin, _token(_claims(starts_days=-5, ends_days=100))
            )
            kept = await world_.licenses.load_by_id(longer.ref_id)
            return result, longer, kept

        result, longer, kept = _run(scenario)

        assert kept.status == LicenseStatus.ACTIVE
        assert result.access.ends_at == days(700)

    def test_a_renewal_that_starts_later_waits(self) -> None:
        """Nothing is replaced until the renewal starts."""

        async def scenario(world_: World) -> tuple[Any, License]:
            admin = await world_.user(5)
            current = await world_.license(admin, starts_days=-10, ends_days=30)
            result = await _upload(
                world_, admin, _token(_claims(starts_days=30, ends_days=395))
            )
            return result, await world_.licenses.load_by_id(current.ref_id)

        result, current = _run(scenario)

        assert current.status == LicenseStatus.ACTIVE
        assert result.access.state == AccessState.LICENSED
        assert result.access.ends_at == days(30)
        assert result.new_license.status == LicenseStatus.ACTIVE

    def test_a_license_in_its_grace_period_is_accepted(self) -> None:
        """It has run out, but there are days of grace left, so it still works."""
        claims = _claims(starts_days=-400, ends_days=-10, grace_days=30)

        async def scenario(world_: World) -> Any:
            return await _upload(world_, await world_.user(5), _token(claims))

        assert _run(scenario).access.state == AccessState.GRACE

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
    def test_it_refuses_what_it_cannot_use_and_says_why(
        self, what: str, message: str
    ) -> None:
        """Each refusal has its own words, and stores nothing."""

        async def scenario(world_: World) -> int:
            admin = await world_.user(5)
            token = _token(_claims())
            if what == "hosted":
                token = _token(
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
                token = _token(_claims(starts_days=-400, ends_days=-100, grace_days=30))
            elif what == "forged":
                token = _token(
                    _claims(),
                    LicenseSigningKey(
                        kid=_KEY.kid, private_key=LicensePrivateKey.generate()
                    ),
                )
            elif what == "not-a-license":
                token = LicenseTokenText("a.b.c")
            before = len(await _instance_licenses(world_))
            with pytest.raises(InputValidationError, match=message):
                await _upload(world_, admin, token)
            return len(await _instance_licenses(world_)) - before

        assert _run(scenario) == 0

    def test_a_forged_license_is_the_error_of_a_bad_token(self) -> None:
        """So that the client can tell a bad file from a bad request."""
        forged = _token(
            _claims(),
            LicenseSigningKey(kid=_KEY.kid, private_key=LicensePrivateKey.generate()),
        )

        async def scenario(world_: World) -> None:
            await _upload(world_, await world_.user(5), forged)

        with pytest.raises(InvalidLicenseTokenError):
            _run(scenario)

    def test_a_machine_with_no_signing_key_trusts_no_development_license(self) -> None:
        """The key a license is checked against is the machine's, or none."""

        async def scenario(world_: World) -> None:
            admin = await world_.user(5)
            await _use_case(
                UploadLicenseUseCase, key=None
            )._perform_transactional_mutation(
                world_.uow,
                SimpleNamespace(),
                _mutation_context(admin),
                UploadLicenseArgs(token=_token(_claims())),
            )

        with pytest.raises(InvalidLicenseTokenError, match="does not trust"):
            _run(scenario)


class TestWhereLicensingUseCasesAreAvailable:
    """Uploading and seeing the license is for admins of an instance."""

    @pytest.mark.parametrize(
        "use_case",
        [UploadLicenseUseCase, AdminLoadLicenseInfoUseCase, AdminLoadLicenseUseCase],
    )
    def test_they_are_for_admins_and_not_for_hosted(self, use_case: Any) -> None:
        """Hosted has no admins, and a license page would mean nothing there."""
        props = lambda hosting: SimpleNamespace(hosting=hosting)  # noqa: E731

        assert tuple(use_case.get_only_for_use_case_context()) == (UserRole.ADMIN,)
        for hosting, expected in (
            (Hosting.HOSTED_GLOBAL, False),
            (Hosting.SELF_HOSTED, True),
            (Hosting.LOCAL, True),
        ):
            assert (
                JupiterGlobalProperties.allows(
                    props(hosting),  # type: ignore[arg-type]
                    use_case.get_only_for_globally(),
                    use_case.get_excluded_globally(),
                )
                == expected
            )

    def test_making_a_license_by_hand_is_a_test_helper_for_admins(self) -> None:
        """It is there everywhere but in production, for admins."""
        use_case = IssueManualLicenseUseCase
        props = lambda env: SimpleNamespace(env=env)  # noqa: E731

        assert tuple(use_case.get_only_for_use_case_context()) == (UserRole.ADMIN,)
        for env, expected in (
            (Env.PRODUCTION, False),
            (Env.STAGING, True),
            (Env.LOCAL, True),
        ):
            assert (
                JupiterGlobalProperties.allows(
                    props(env),  # type: ignore[arg-type]
                    use_case.get_only_for_globally(),
                    use_case.get_excluded_globally(),
                )
                == expected
            )


class TestIssueManualLicense:
    """A developer makes a license file to try uploading."""

    def _issue(self, key: LicenseSigningKey | None) -> Any:
        async def scenario(world_: World) -> Any:
            admin = await world_.user(5)
            return await _use_case(IssueManualLicenseUseCase, key=key)._execute(
                _readonly_context(admin),
                IssueManualLicenseArgs(
                    seats=LicenseSeats(7),
                    duration_days=LicenseDurationDays(90),
                    grace_days=LicenseGraceDays(14),
                    licensee_name=LicenseeName("The Smiths"),
                    licensee_email=None,
                ),
            )

        return _run(scenario)

    def test_it_signs_a_self_hosted_license_that_verifies(self) -> None:
        """What comes out is what an upload accepts, with what was asked for."""
        result = self._issue(_KEY)

        verified = VerifiedLicense.from_license_text(
            result.token, build_trusted_public_keys(Env.LOCAL, _KEY)
        )
        claims = verified.claims
        assert claims.channel == LicenseChannel.SELF_HOSTED
        assert claims.holder_kind == LicenseHolderKind.INSTANCE
        assert claims.seats == LicenseSeats(7)
        assert claims.starts_at == NOW
        assert claims.ends_at == days(90)
        assert claims.grace_days == LicenseGraceDays(14)
        assert claims.licensee_name == LicenseeName("The Smiths")

    def test_it_says_so_when_there_is_nothing_to_sign_with(self) -> None:
        """With no key, the message tells a developer what to do."""
        with pytest.raises(InputValidationError, match="LICENSE_SIGNING_PRIVATE_KEY"):
            self._issue(None)


class TestLoadLicenseInfo:
    """An admin sees where the instance stands."""

    def test_it_shows_the_license_the_history_and_the_seats_used(self) -> None:
        """The current one, all of them newest first, and users plus invites."""

        async def scenario(world_: World) -> Any:
            admin = await world_.user(40)
            await world_.user(30)
            old = await world_.license(
                admin,
                starts_days=-40,
                ends_days=-5,
                grace_days=0,
                installed_days_ago=40,
            )
            await world_.supersede(old)
            current = await world_.license(
                admin, starts_days=-5, ends_days=360, installed_days_ago=5, seats=9
            )
            await world_.invite(admin, "bob@example.com")
            await world_.invite(admin, "cat@example.com")
            result = await _use_case(
                AdminLoadLicenseInfoUseCase
            )._perform_transactional_read(
                world_.uow, _readonly_context(admin), AdminLoadLicenseInfoArgs()
            )
            return result, current, old

        result, current, old = _run(scenario)

        assert result.access.state == AccessState.LICENSED
        assert result.access.seats == LicenseSeats(9)
        assert result.current is not None
        assert result.current.ref_id == current.ref_id
        assert [summary.ref_id for summary in result.licenses] == [
            current.ref_id,
            old.ref_id,
        ]
        assert result.licenses[1].status == LicenseStatus.SUPERSEDED
        assert result.seats_used == 4

    def test_with_no_license_in_force_there_is_no_current_one(self) -> None:
        """An instance whose licenses ran out is read-only, and has none current."""

        async def scenario(world_: World) -> Any:
            admin = await world_.user(400)
            await world_.license(
                admin,
                starts_days=-390,
                ends_days=-40,
                grace_days=0,
                installed_days_ago=390,
            )
            return await _use_case(
                AdminLoadLicenseInfoUseCase
            )._perform_transactional_read(
                world_.uow, _readonly_context(admin), AdminLoadLicenseInfoArgs()
            )

        result = _run(scenario)

        assert result.access.state == AccessState.READ_ONLY
        assert len(result.licenses) == 1
        assert result.seats_used == 1


class TestLoadLicense:
    """An admin opens one license of the instance."""

    def _load(self, ref_id: Any, scenario_setup: Any) -> Any:
        async def scenario(world_: World) -> Any:
            admin = await world_.user(40)
            known = await scenario_setup(world_, admin)
            return await _use_case(AdminLoadLicenseUseCase)._perform_transactional_read(
                world_.uow,
                _readonly_context(admin),
                AdminLoadLicenseArgs(ref_id=known if ref_id is None else ref_id),
            )

        return _run(scenario)

    def test_it_shows_the_license_as_of_now(self) -> None:
        """What is stored, where it stands, and where it came from."""

        async def setup(world_: World, admin: User) -> Any:
            return (await world_.license(admin, seats=9)).ref_id

        result = self._load(None, setup)

        assert result.license.seats == LicenseSeats(9)
        assert result.license.status == LicenseStatus.ACTIVE
        assert result.license.state == AccessState.LICENSED
        assert result.license.source == LicenseSource.MANUAL

    def test_a_replaced_license_can_still_be_opened(self) -> None:
        """History is the point: it says it was replaced, and is not in force."""

        async def setup(world_: World, admin: User) -> Any:
            old = await world_.license(admin)
            return (await world_.supersede(old)).ref_id

        result = self._load(None, setup)

        assert result.license.status == LicenseStatus.SUPERSEDED
        assert result.license.state is None

    def test_a_license_of_a_user_is_not_the_instances_to_show(self) -> None:
        """The one each user starts with is found like one that never was."""

        async def setup(world_: World, admin: User) -> Any:
            return (
                await world_.initial(admin, LicenseHolderKind.USER, days_ago=1)
            ).ref_id

        with pytest.raises(EntityNotFoundError):
            self._load(None, setup)

    def test_a_license_that_is_not_there_is_not_found(self) -> None:
        """An id nobody has."""

        async def setup(world_: World, admin: User) -> Any:
            return None

        with pytest.raises(EntityNotFoundError):
            self._load(EntityId("9999"), setup)


class TestCountSeatsUsed:
    """A seat is a user who is here, or an invite that is still open."""

    def test_archived_users_and_closed_invites_do_not_count(self) -> None:
        """Only pending invites and users who are not archived."""

        async def scenario(world_: World) -> int:
            admin = await world_.user(60)
            await world_.user(50)
            await world_.user(50, archived=True)
            await world_.invite(admin, "pending@example.com", invited_days_ago=1)
            await world_.invite(admin, "expired@example.com", invited_days_ago=45)
            return await CountSeatsUsedService().do_it(world_.uow, NOW)

        assert _run(scenario) == 3
