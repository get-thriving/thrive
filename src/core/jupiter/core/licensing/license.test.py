"""Tests for a license in force, and what it gives over time."""

import pytest
from jupiter.core.licensing.access_state import AccessState
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.kid import LicenseKid
from jupiter.core.licensing.license import (
    INITIAL_INSTANCE_LICENSE_SEATS,
    INITIAL_LICENSE_DAYS,
    License,
)
from jupiter.core.licensing.source import LicenseSource
from jupiter.core.licensing.status import LicenseStatus
from jupiter.core.licensing.testing.builders import (
    LICENSE_ENDS,
    LICENSE_STARTS,
    dev_token,
    instance_claims,
)
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp

_DAY = 24 * 60


def _at(minutes_from_start: int) -> Timestamp:
    return LICENSE_STARTS.add_minutes(minutes_from_start)


def _uploaded() -> License:
    claims = instance_claims()
    return License.new_license(
        make_domain_context(LICENSE_STARTS),
        license_domain_ref_id=EntityId("3"),
        holder_kind=claims.holder_kind,
        channel=claims.channel,
        source=LicenseSource.UPLOAD,
        seats=claims.seats,
        starts_at=claims.starts_at,
        ends_at=claims.ends_at,
        grace_days=claims.grace_days,
        token=dev_token(claims),
        jti=claims.jti,
        kid=LicenseKid("dev-1"),
        licensee_name=claims.licensee_name,
        licensee_email=claims.licensee_email,
    )


def test_a_signed_license_starts_active_with_what_it_says() -> None:
    """The claims become the license, named after its jti."""
    lic = _uploaded()

    assert lic.status == LicenseStatus.ACTIVE
    assert lic.source == LicenseSource.UPLOAD
    assert (lic.starts_at, lic.ends_at) == (LICENSE_STARTS, LICENSE_ENDS)
    assert lic.token is not None
    assert str(lic.name) == f"License {lic.jti}"
    assert lic.license_domain.ref_id == EntityId("3")


@pytest.mark.parametrize(
    ("holder_kind", "channel", "seats"),
    [
        (LicenseHolderKind.USER, LicenseChannel.HOSTED, 1),
        (
            LicenseHolderKind.INSTANCE,
            LicenseChannel.SELF_HOSTED,
            INITIAL_INSTANCE_LICENSE_SEATS,
        ),
    ],
)
def test_the_initial_license_is_a_trial_of_thirty_days(
    holder_kind: LicenseHolderKind, channel: LicenseChannel, seats: int
) -> None:
    """Unsigned, no grace: a user gets one seat, an instance a handful."""
    lic = License.new_initial_license(
        make_domain_context(LICENSE_STARTS), EntityId("3"), holder_kind
    )

    assert lic.source == LicenseSource.INITIAL
    assert lic.channel == channel
    assert lic.seats.the_seats == seats
    assert lic.token is None
    assert lic.kid is None
    assert lic.ends_at == _at(INITIAL_LICENSE_DAYS * _DAY)
    assert lic.grace_ends_at == lic.ends_at
    assert lic.access_state_at(_at(0)) == AccessState.TRIAL
    assert lic.access_state_at(_at(INITIAL_LICENSE_DAYS * _DAY - 1)) == (
        AccessState.TRIAL
    )
    assert lic.access_state_at(_at(INITIAL_LICENSE_DAYS * _DAY)) is None


def test_a_license_is_licensed_then_in_grace_then_over() -> None:
    """Not before it starts, licensed to its end, in grace for its grace days."""
    lic = _uploaded()
    grace_end = LICENSE_ENDS.add_minutes(lic.grace_days.the_days * _DAY)

    assert lic.grace_ends_at == grace_end
    assert lic.access_state_at(_at(-1)) is None
    assert lic.access_state_at(_at(0)) == AccessState.LICENSED
    assert lic.access_state_at(LICENSE_ENDS.add_minutes(-1)) == AccessState.LICENSED
    assert lic.access_state_at(LICENSE_ENDS) == AccessState.GRACE
    assert lic.access_state_at(grace_end.add_minutes(-1)) == AccessState.GRACE
    assert lic.access_state_at(grace_end) is None


@pytest.mark.parametrize(
    ("change", "status"),
    [
        (License.supersede, LicenseStatus.SUPERSEDED),
        (License.revoke, LicenseStatus.REVOKED),
    ],
)
def test_a_license_taken_out_of_force_gives_nothing(
    change: object, status: LicenseStatus
) -> None:
    """Superseded or revoked, it gives no access, even in its period."""
    lic = _uploaded()
    changed = change(lic, make_domain_context(_at(10)))  # type: ignore[operator]

    assert changed.status == status
    assert changed.access_state_at(_at(20)) is None


def test_a_license_moved_to_another_domain_is_otherwise_the_same() -> None:
    """What it says and its status stay as they were."""
    license_ = _uploaded()

    moved = license_.move_to(make_domain_context(), EntityId("42"))

    assert moved.license_domain.ref_id == EntityId("42")
    assert moved.jti == license_.jti
    assert moved.ends_at == license_.ends_at
    assert moved.status == license_.status
