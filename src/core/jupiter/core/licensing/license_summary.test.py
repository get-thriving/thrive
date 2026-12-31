"""Tests for what an admin sees of a license."""

from jupiter.core.licensing.access_state import AccessState
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.license import License
from jupiter.core.licensing.license_summary import LicenseSummary
from jupiter.core.licensing.status import LicenseStatus
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME

_DAY = 24 * 60


def _initial_license() -> License:
    return License.new_initial_license(
        make_domain_context(DEFAULT_TEST_TIME),
        license_domain_ref_id=EntityId("1"),
        holder_kind=LicenseHolderKind.INSTANCE,
    ).assign_ref_id(EntityId("7"))


def test_a_summary_is_made_from_a_license() -> None:
    """With the license's fields and when it was installed."""
    installed = _initial_license()

    summary = LicenseSummary.from_license(installed, DEFAULT_TEST_TIME)

    assert summary.ref_id == EntityId("7")
    assert summary.jti == installed.jti
    assert summary.holder_kind == LicenseHolderKind.INSTANCE
    assert summary.channel == installed.channel
    assert summary.source == installed.source
    assert summary.status == LicenseStatus.ACTIVE
    assert summary.seats == installed.seats
    assert summary.starts_at == installed.starts_at
    assert summary.ends_at == installed.ends_at
    assert summary.grace_ends_at == installed.grace_ends_at
    assert summary.licensee_name is None
    assert summary.installed_time == installed.created_time


def test_the_state_depends_on_when_it_is_asked() -> None:
    """A trial while the initial license lasts, nothing after."""
    installed = _initial_license()

    assert LicenseSummary.from_license(installed, DEFAULT_TEST_TIME).state == (
        AccessState.TRIAL
    )
    assert (
        LicenseSummary.from_license(
            installed, DEFAULT_TEST_TIME.add_minutes(31 * _DAY)
        ).state
        is None
    )
