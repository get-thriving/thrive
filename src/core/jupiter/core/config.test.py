"""Tests for Thrive's configuration: what each deployment allows, and who."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from types import SimpleNamespace
from typing import Any, cast

import pytest
from jupiter.core.backend_blend import JupiterAuthProvider, JupiterCommerceBackend
from jupiter.core.config import (
    JupiterGlobalProperties,
    JupiterLoggedInMutationContext,
    JupiterLoggedInMutationUseCase,
    JupiterLoggedInReadonlyContext,
    build_trusted_public_keys,
    checked_commerce_backend,
    checked_license_signing_key,
    effective_auth_provider,
    effective_hosting,
)
from jupiter.core.env import Env
from jupiter.core.hosting import Hosting
from jupiter.core.licensing.invalid_license_token_error import InvalidLicenseTokenError
from jupiter.core.licensing.kid import LicenseKid
from jupiter.core.licensing.license_required_error import LicenseRequiredError
from jupiter.core.licensing.private_key import LicensePrivateKey
from jupiter.core.licensing.testing.builders import (
    DEV_LICENSE_KID,
    DEV_SIGNING_KEY,
    dev_token,
    instance_claims,
    verify_license,
)
from jupiter.core.licensing.testing.sqlite_world import (
    LicensingWorld,
    licensing_mutation_context,
    licensing_use_case,
    run_in_licensing_world,
)
from jupiter.core.licensing.verified_license import VerifiedLicense
from jupiter.core.universe import Universe
from jupiter.core.users.role import UserRole
from jupiter.framework.use_case import mutation_use_case, readonly_use_case


@pytest.mark.parametrize("configured", list(JupiterAuthProvider))
def test_self_hosted_signs_in_with_a_password_only(
    configured: JupiterAuthProvider,
) -> None:
    """Google and Apple are not for self-hosted, whatever it was set to."""
    assert (
        effective_auth_provider(configured, Hosting.SELF_HOSTED)
        == JupiterAuthProvider.LOCAL
    )


@pytest.mark.parametrize("hosting", [Hosting.HOSTED_GLOBAL, Hosting.LOCAL])
@pytest.mark.parametrize("configured", list(JupiterAuthProvider))
def test_hosted_and_local_use_what_they_were_set_to(
    configured: JupiterAuthProvider, hosting: Hosting
) -> None:
    """Nothing changes where Google and Apple are meant to work."""
    assert effective_auth_provider(configured, hosting) == configured


_THRIVE = Universe("thrive")


_DEV = Universe("dev")


_MINE = Universe("my-company")


def test_universe_says_how_it_is_hosted() -> None:
    """Thrive is hosted, dev is local, and any other is self-hosted."""
    assert _THRIVE.hosting == Hosting.HOSTED_GLOBAL
    assert _DEV.hosting == Hosting.LOCAL
    assert _MINE.hosting == Hosting.SELF_HOSTED


@pytest.mark.parametrize("configured", [None, ""])
@pytest.mark.parametrize("universe", [_THRIVE, _DEV, _MINE])
def test_nothing_set_is_what_the_universe_says(
    universe: Universe, configured: str | None
) -> None:
    """Without `HOSTING`, the universe decides, as it always did."""
    assert effective_hosting(universe, configured) == universe.hosting


@pytest.mark.parametrize("hosting", list(Hosting))
@pytest.mark.parametrize("universe", [_THRIVE, _DEV, _MINE])
def test_what_was_set_wins(universe: Universe, hosting: Hosting) -> None:
    """`HOSTING` makes a development instance behave as any of them."""
    assert effective_hosting(universe, hosting.value) == hosting


def test_something_that_is_not_a_hosting_is_refused() -> None:
    """A typo is an error, not a quiet fallback."""
    with pytest.raises(Exception, match="Invalid HOSTING 'hosted'"):
        effective_hosting(_DEV, "hosted")


def _admin_only(decorator: Any) -> Any:
    @decorator(UserRole.ADMIN, exclude_globally=[Hosting.HOSTED_GLOBAL])
    class AdminOnlyUseCase:
        """A stand-in for an admin-only use case."""

    return AdminOnlyUseCase


ReadonlyAdminOnly = _admin_only(readonly_use_case)


MutationAdminOnly = _admin_only(mutation_use_case)


def _context(kind: Any, role: UserRole) -> Any:
    fields: dict[str, Any] = {
        "auth_token": SimpleNamespace(),
        "user": SimpleNamespace(role=role),
        "workspace": SimpleNamespace(),
    }
    if kind is JupiterLoggedInMutationContext:
        fields["domain_context"] = None
    return kind(**fields)


def _global_properties(hosting: Hosting) -> Any:
    return cast(Any, SimpleNamespace(hosting=hosting))


# Both logged-in contexts refuse by role.
_BOTH_CONTEXTS = pytest.mark.parametrize(
    ("kind", "use_case"),
    [
        (JupiterLoggedInReadonlyContext, ReadonlyAdminOnly),
        (JupiterLoggedInMutationContext, MutationAdminOnly),
    ],
)


@_BOTH_CONTEXTS
def test_standard_user_is_refused(kind: Any, use_case: Any) -> None:
    """A standard user is refused, and told which role was needed."""
    context = _context(kind, UserRole.STANDARD)

    assert context.allows(use_case.get_only_for_use_case_context()) == UserRole.ADMIN


@_BOTH_CONTEXTS
def test_admin_is_allowed(kind: Any, use_case: Any) -> None:
    """An admin is let through."""
    context = _context(kind, UserRole.ADMIN)

    assert context.allows(use_case.get_only_for_use_case_context()) is None


@_BOTH_CONTEXTS
def test_role_inside_a_list_is_checked_too(kind: Any, use_case: Any) -> None:
    """A role given inside a list of requirements is checked as well."""
    assert _context(kind, UserRole.STANDARD).allows([[UserRole.ADMIN]]) == (
        UserRole.ADMIN
    )
    assert _context(kind, UserRole.ADMIN).allows([[UserRole.ADMIN]]) is None


# Admin use cases are not there on hosted, whoever asks.
_BOTH_USE_CASES = pytest.mark.parametrize(
    "use_case", [ReadonlyAdminOnly, MutationAdminOnly]
)


@_BOTH_USE_CASES
def test_refused_on_hosted_global(use_case: Any) -> None:
    """The deployment refuses it before any role is looked at."""
    properties = _global_properties(Hosting.HOSTED_GLOBAL)

    assert not JupiterGlobalProperties.allows(
        properties,
        use_case.get_only_for_globally(),
        use_case.get_excluded_globally(),
    )


@_BOTH_USE_CASES
@pytest.mark.parametrize("hosting", [Hosting.SELF_HOSTED, Hosting.LOCAL])
def test_available_on_instances(use_case: Any, hosting: Hosting) -> None:
    """Self-hosted and local deployments get them."""
    properties = _global_properties(hosting)

    assert JupiterGlobalProperties.allows(
        properties,
        use_case.get_only_for_globally(),
        use_case.get_excluded_globally(),
    )


def test_the_signing_key_of_a_machine_is_trusted_outside_production() -> None:
    """What the machine signs with verifies against the public half of its key."""
    trusted = build_trusted_public_keys(Env.LOCAL, DEV_SIGNING_KEY)

    assert DEV_LICENSE_KID in trusted
    token = dev_token(instance_claims())
    assert VerifiedLicense.from_license_text(token, trusted).kid == DEV_LICENSE_KID


def test_a_machine_without_a_signing_key_trusts_no_dev_license() -> None:
    """With no signing key configured, a license signed with one is not trusted."""
    token = dev_token(instance_claims())

    assert DEV_LICENSE_KID not in build_trusted_public_keys(Env.LOCAL, None)
    with pytest.raises(InvalidLicenseTokenError, match="does not trust"):
        VerifiedLicense.from_license_text(
            token, build_trusted_public_keys(Env.LOCAL, None)
        )


@pytest.mark.parametrize("env", [Env.LOCAL, Env.STAGING])
def test_development_and_staging_trust_the_dev_key(env: Env) -> None:
    """Dev licenses are good in the places that are not production."""
    token = dev_token(instance_claims())

    assert verify_license(token, env).kid == DEV_LICENSE_KID


def test_a_dev_key_license_is_refused_by_a_production_build() -> None:
    """Production trusts none of the development keys, even when handed one."""
    token = dev_token(instance_claims())

    assert DEV_LICENSE_KID not in build_trusted_public_keys(
        Env.PRODUCTION, DEV_SIGNING_KEY
    )
    with pytest.raises(InvalidLicenseTokenError, match="does not trust"):
        verify_license(token, Env.PRODUCTION)


def _properties(commerce_backend: JupiterCommerceBackend) -> Any:
    return cast(
        Any,
        SimpleNamespace(
            commerce_backend=commerce_backend,
            hosting=Hosting.HOSTED_GLOBAL,
            env=Env.PRODUCTION,
        ),
    )


_SIGNING_KEY_PEM = LicensePrivateKey.generate().the_pem


@pytest.mark.parametrize("hosting", list(Hosting))
@pytest.mark.parametrize("configured", [None, ""])
def test_nothing_set_is_noop(configured: str | None, hosting: Hosting) -> None:
    """Without `COMMERCE`, nothing is sold, wherever the instance runs."""
    assert checked_commerce_backend(configured, hosting) == JupiterCommerceBackend.NOOP


@pytest.mark.parametrize("hosting", list(Hosting))
def test_noop_is_fine_everywhere(hosting: Hosting) -> None:
    """Selling nothing is always allowed."""
    assert checked_commerce_backend("noop", hosting) == JupiterCommerceBackend.NOOP


@pytest.mark.parametrize("hosting", [Hosting.HOSTED_GLOBAL, Hosting.LOCAL])
def test_stripe_is_allowed_where_it_can_sell(hosting: Hosting) -> None:
    """Hosted sells, and a development instance can try it with test keys."""
    assert checked_commerce_backend("stripe", hosting) == JupiterCommerceBackend.STRIPE


def test_stripe_is_refused_on_a_self_hosted_instance() -> None:
    """A self-hosted instance can never sell, so it refuses to start."""
    with pytest.raises(Exception, match="not allowed on a self-hosted instance"):
        checked_commerce_backend("stripe", Hosting.SELF_HOSTED)


def test_something_that_is_not_a_backend_is_refused() -> None:
    """A typo is an error, not a quiet fallback."""
    with pytest.raises(Exception, match="Invalid COMMERCE 'paypal'"):
        checked_commerce_backend("paypal", Hosting.HOSTED_GLOBAL)


@pytest.mark.parametrize(
    ("commerce_backend", "allowed"),
    [(JupiterCommerceBackend.STRIPE, True), (JupiterCommerceBackend.NOOP, False)],
)
def test_commerce_use_cases_exist_only_with_stripe(
    commerce_backend: JupiterCommerceBackend, allowed: bool
) -> None:
    """`only_for_globally=[STRIPE]` offers a use case when selling is on."""
    assert (
        JupiterGlobalProperties.allows(
            _properties(commerce_backend), [JupiterCommerceBackend.STRIPE], None
        )
        is allowed
    )


@pytest.mark.parametrize(
    ("commerce_backend", "allowed"),
    [(JupiterCommerceBackend.STRIPE, False), (JupiterCommerceBackend.NOOP, True)],
)
def test_a_use_case_can_be_left_out_of_selling(
    commerce_backend: JupiterCommerceBackend, allowed: bool
) -> None:
    """`exclude_globally=[STRIPE]` does the opposite."""
    assert (
        JupiterGlobalProperties.allows(
            _properties(commerce_backend), None, [JupiterCommerceBackend.STRIPE]
        )
        is allowed
    )


@pytest.mark.parametrize("configured", [None, ""])
def test_no_signing_key_set_means_no_signing_key(configured: str | None) -> None:
    """Self-hosted instances, and anyone without a key, have none."""
    assert (
        checked_license_signing_key(configured, configured, JupiterCommerceBackend.NOOP)
        is None
    )


@pytest.mark.parametrize("configured", [None, ""])
def test_selling_needs_a_signing_key(configured: str | None) -> None:
    """With `COMMERCE=stripe` licenses are issued, so a key is required."""
    with pytest.raises(Exception, match="required when COMMERCE=stripe"):
        checked_license_signing_key(
            configured, configured, JupiterCommerceBackend.STRIPE
        )


def test_selling_with_a_signing_key_is_fine() -> None:
    """The key is what makes selling possible."""
    assert (
        checked_license_signing_key(
            "dev-1", _SIGNING_KEY_PEM, JupiterCommerceBackend.STRIPE
        )
        is not None
    )


def test_a_signing_key_has_its_id_and_the_private_key() -> None:
    """The two it is configured by become one key."""
    checked = checked_license_signing_key(
        "dev-1", _SIGNING_KEY_PEM, JupiterCommerceBackend.NOOP
    )

    assert checked is not None
    assert checked.kid == LicenseKid("dev-1")
    assert checked.private_key.the_pem == _SIGNING_KEY_PEM.strip()


@pytest.mark.parametrize(
    ("kid", "pem"),
    [("dev-1", None), ("dev-1", ""), (None, _SIGNING_KEY_PEM)],
    # The key is made afresh on each run, so it cannot name a test: parallel
    # workers must collect the same names.
    ids=["no-key", "empty-key", "no-id"],
)
def test_the_id_and_the_key_come_together(kid: str | None, pem: str | None) -> None:
    """One without the other is a mistake that stops the process."""
    with pytest.raises(Exception, match="together or not at all"):
        checked_license_signing_key(kid, pem, JupiterCommerceBackend.NOOP)


def test_a_bad_signing_key_stops_the_process() -> None:
    """A key that is not Ed25519 is caught at startup, not at the first license."""
    with pytest.raises(Exception, match="not a valid PEM key"):
        checked_license_signing_key("dev-1", "not a key", JupiterCommerceBackend.NOOP)


class _Gated(JupiterLoggedInMutationUseCase[Any, None]):
    requires_license = True

    async def _perform_mutation(
        self, progress_reporter: Any, context: Any, args: Any
    ) -> None:
        return None


# A mutation that needs a license.
def test_a_gated_use_case_is_refused_before_anything_runs() -> None:
    """With nothing in force, the check comes first."""

    @asynccontextmanager
    async def unit_of_work(uow: Any) -> AsyncIterator[Any]:
        yield uow

    async def scenario(world_: LicensingWorld) -> None:
        admin = await world_.user(60)
        await world_.license(admin, starts_days=-100, ends_days=-40, grace_days=30)
        gated = licensing_use_case(_Gated)
        gated._ports = SimpleNamespace(
            domain_storage_engine=SimpleNamespace(
                get_unit_of_work=lambda: unit_of_work(world_.uow)
            )
        )
        await gated._perform_pre_mutation_work(
            SimpleNamespace(), licensing_mutation_context(admin), SimpleNamespace()
        )

    with pytest.raises(LicenseRequiredError):
        run_in_licensing_world(scenario)
