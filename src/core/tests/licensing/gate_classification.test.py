"""Every mutation use case is either gated by the license or open on purpose.

A mutation that makes or changes what a user keeps needs a license in force
(`requires_license`, see ADR 0024). Archive, remove, settings, the account and a
few others stay open, so that a read-only user can tidy up and manage themselves.

Getting this wrong goes unnoticed: a missed gate lets a read-only account keep
writing, and no other test is in a position to see it. So a mutation use case
that is neither gated nor named in `STAYS_OPEN` fails here, and whoever adds it
has to decide.
"""

import importlib
import inspect
import pkgutil
from collections.abc import Iterator

import jupiter.core
from jupiter.core.config import JupiterLoggedInMutationUseCase

# The use cases, and the bases, that stay open on purpose. A use case is open on
# purpose when it, or a class it extends, is named here. Keep each entry to a
# reason: what a read-only user must still be able to do.
STAYS_OPEN: frozenset[str] = frozenset(
    {
        # Tidying up: archive and remove, whatever the entity.
        "JupiterArchiveCrownEntityUseCase",
        "JupiterRemoveCrownEntityUseCase",
        "JupiterArchiveLeafSupportEntityUseCase",
        "JupiterRemoveLeafSupportEntityUseCase",
        # Settings, of the user, the workspace and each app.
        "CalendarUpdateSettingsUseCase",
        "JournalUpdateSettingsUseCase",
        "LifePlanUpdateEvalSettingsUseCase",
        "TimePlanUpdateSettingsUseCase",
        "WorkingMemUpdateSettingsUseCase",
        "WebUiSettingsResetKeyBindingsUseCase",
        "WebUiSettingsUpdateUseCase",
        "UserUpdateUseCase",
        "UserChangeFeatureFlagsUseCase",
        "UserAvatarClearUseCase",
        "UserAvatarUploadUseCase",
        "WorkspaceUpdateUseCase",
        "WorkspaceChangeFeatureFlagsUseCase",
        # The account and signing in: they must work to get out of read-only.
        "CloseAccountUseCase",
        "UnlinkAuthMethodUseCase",
        "LinkAppleUseCase",
        "LinkAppleNativeUseCase",
        "LinkGoogleUseCase",
        "LinkGoogleNativeUseCase",
        "AddLocalAuthUseCase",
        "ChangePasswordUseCase",
        "OAuthGrantArchiveUseCase",
        "OAuthGrantCreateUseCase",
        # Getting a license in, and the admin's way of managing who is here.
        "UploadLicenseUseCase",
        # Paying, which is how a read-only user stops being one, and the portal
        # where they fix a payment that failed.
        "CreateCheckoutSessionUseCase",
        "CreatePortalSessionUseCase",
        # Looking at an invoice they already paid.
        "CreateInvoicePageUseCase",
        "AdminCreateInviteUseCase",
        "AdminRemoveUserUseCase",
        "AdminRevokeInviteUseCase",
        "PromoteToAdminUseCase",
        # Sharing: who can see what is about access, not about content.
        "AcknowledgeAccessInviteUseCase",
        "CancelAccessToEntityUseCase",
        "RequestAccessToEntityUseCase",
        # Maintenance that someone runs by hand, and that only tidies or counts.
        "GCDoUseCase",
        "StatsDoUseCase",
    }
)


def _all_subclasses(cls: type) -> Iterator[type]:
    for sub in cls.__subclasses__():
        yield sub
        yield from _all_subclasses(sub)


def _mutation_use_cases() -> list[type]:
    for module in pkgutil.walk_packages(jupiter.core.__path__, "jupiter.core."):
        importlib.import_module(module.name)
    return sorted(
        {
            cls
            for cls in _all_subclasses(JupiterLoggedInMutationUseCase)
            if not inspect.isabstract(cls)
            and cls.__module__.startswith("jupiter.core.")
            # What only runs on development and test instances.
            and ".test_helper." not in cls.__module__
        },
        key=lambda cls: (cls.__module__, cls.__name__),
    )


def _names_in_lineage(cls: type) -> set[str]:
    return {base.__name__ for base in cls.__mro__}


class TestEveryMutationIsClassified:
    """A new mutation use case has to be gated, or named as open."""

    def test_each_one_is_gated_or_open_on_purpose(self) -> None:
        """Fails with the names of those nobody has decided about."""
        unclassified = [
            f"{cls.__module__}.{cls.__name__}"
            for cls in _mutation_use_cases()
            if not cls.requires_license  # type: ignore[attr-defined]
            and not (_names_in_lineage(cls) & STAYS_OPEN)
        ]

        assert unclassified == [], (
            "These mutation use cases are not gated by the license and are not "
            "in STAYS_OPEN. Set `requires_license = True` on them if they make or "
            "change what a user keeps, or add them to STAYS_OPEN with a reason "
            "if they must keep working when the account is read-only:\n"
            + "\n".join(unclassified)
        )

    def test_nothing_on_the_open_list_is_stale(self) -> None:
        """An entry has to name a class that exists, and that really is open."""
        everything = {
            base.__name__: base
            for cls in _mutation_use_cases()
            for base in cls.__mro__
            if issubclass(base, JupiterLoggedInMutationUseCase)
        }

        missing = sorted(STAYS_OPEN - set(everything))
        gated = sorted(
            name
            for name in STAYS_OPEN & set(everything)
            if everything[name].requires_license  # type: ignore[attr-defined]
        )

        assert missing == [], f"On STAYS_OPEN but no longer there: {missing}"
        assert gated == [], f"On STAYS_OPEN but gated: {gated}"
