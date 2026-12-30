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
from typing import Any

import jupiter.core
import pytest
from jupiter.core.config import JupiterLoggedInMutationUseCase
from jupiter.core.crown_entity_support import (
    JupiterArchiveCrownEntityUseCase,
    JupiterCreateCrownEntityUseCase,
    JupiterRemoveCrownEntityUseCase,
    JupiterUpdateCrownEntityUseCase,
)
from jupiter.core.leaf_support_entity_support import (
    JupiterArchiveLeafSupportEntityUseCase,
    JupiterCreateLeafSupportEntityUseCase,
    JupiterRemoveLeafSupportEntityUseCase,
    JupiterUpdateLeafSupportEntityUseCase,
    JupiterUpsertLeafSupportEntityUseCase,
)
from jupiter.core.licensing.use_case.upload_license import UploadLicenseUseCase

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
        # The devices, which register as the workspace loads and are not content.
        "DeviceRegisterUseCase",
        "DeviceRenameUseCase",
        # Notifications: a read-only user gets none, but can still turn them off.
        "NotificationSettingsUpdateUseCase",
        "NotificationsDisconnectUseCase",
        "NotificationsReconnectUseCase",
        "NotificationsSendTestUseCase",
        "NotificationsSwitchDeviceUseCase",
        "NotificationsTurnOnUseCase",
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


def test_each_mutation_is_gated_or_open_on_purpose() -> None:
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


def test_nothing_on_the_open_list_is_stale() -> None:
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


# What a license is needed for, and what stays open when read-only.
@pytest.mark.parametrize(
    "base",
    [
        JupiterCreateCrownEntityUseCase,
        JupiterUpdateCrownEntityUseCase,
        JupiterCreateLeafSupportEntityUseCase,
        JupiterUpdateLeafSupportEntityUseCase,
        JupiterUpsertLeafSupportEntityUseCase,
    ],
)
def test_creating_and_changing_what_users_keep_needs_a_license(base: Any) -> None:
    """The create and update bases of crown and support entities are gated."""
    assert base.requires_license is True


@pytest.mark.parametrize(
    "base",
    [
        JupiterArchiveCrownEntityUseCase,
        JupiterRemoveCrownEntityUseCase,
        JupiterArchiveLeafSupportEntityUseCase,
        JupiterRemoveLeafSupportEntityUseCase,
        JupiterLoggedInMutationUseCase,
    ],
)
def test_archiving_removing_and_the_rest_stay_open(base: Any) -> None:
    """Opting in is by base class, so these are not gated by default."""
    assert base.requires_license is False


def test_settings_and_the_account_stay_open() -> None:
    """Changing settings, the workspace and the account is not gated."""
    from jupiter.core.apps.journals.use_case.update_settings import (
        JournalUpdateSettingsUseCase,
    )
    from jupiter.core.apps.life_plan.use_case.update_eval_settings import (
        LifePlanUpdateEvalSettingsUseCase,
    )
    from jupiter.core.users.sub.web_ui_settings.use_case.update import (
        WebUiSettingsUpdateUseCase,
    )
    from jupiter.core.users.use_case.update import UserUpdateUseCase
    from jupiter.core.workspaces.use_case.update import WorkspaceUpdateUseCase

    for cls in (
        JournalUpdateSettingsUseCase,
        LifePlanUpdateEvalSettingsUseCase,
        WebUiSettingsUpdateUseCase,
        UserUpdateUseCase,
        WorkspaceUpdateUseCase,
        UploadLicenseUseCase,
    ):
        assert cls.requires_license is False, cls.__name__


def test_the_use_cases_with_a_base_of_their_own_need_a_license_too() -> None:
    """They make or change what a user keeps without a crown or support base."""
    from jupiter.core.apps.journals.sub.question.use_case.create import (
        JournalQuestionCreateUseCase,
    )
    from jupiter.core.apps.journals.sub.question.use_case.reorder import (
        JournalQuestionReorderUseCase,
    )
    from jupiter.core.apps.life_plan.use_case.update import LifePlanUpdateUseCase
    from jupiter.core.apps.time_plans.sub.question.use_case.create import (
        TimePlanQuestionCreateUseCase,
    )
    from jupiter.core.apps.time_plans.sub.question.use_case.reorder import (
        TimePlanQuestionReorderUseCase,
    )
    from jupiter.core.common.sub.contacts.sub.contact.use_case.create import (
        ContactCreateUseCase,
    )
    from jupiter.core.common.sub.locations.sub.location.use_case.create import (
        LocationCreateUseCase,
    )
    from jupiter.core.common.sub.tags.sub.tag.use_case.create import (
        TagCreateUseCase,
    )
    from jupiter.core.home.use_case.reoder_tabs import ReorderTabsUseCase

    for cls in (
        JournalQuestionCreateUseCase,
        JournalQuestionReorderUseCase,
        LifePlanUpdateUseCase,
        TimePlanQuestionCreateUseCase,
        TimePlanQuestionReorderUseCase,
        ContactCreateUseCase,
        LocationCreateUseCase,
        TagCreateUseCase,
        ReorderTabsUseCase,
    ):
        assert cls.requires_license is True, cls.__name__


def test_the_use_cases_that_generate_things_need_a_license_too() -> None:
    """They make new things for the user without going through a crown base."""
    from jupiter.core.apps.journals.use_case.regen import JournalRegenUseCase
    from jupiter.core.apps.life_plan.use_case.regen import LifePlanRegenUseCase
    from jupiter.core.apps.schedule.sub.external_sync_log.use_case.do import (
        ScheduleExternalSyncDoUseCase,
    )
    from jupiter.core.apps.time_plans.use_case.gen_for_time_plan import (
        TimePlanGenForTimePlanUseCase,
    )
    from jupiter.core.apps.time_plans.use_case.regen import TimePlanRegenUseCase
    from jupiter.core.gen.use_case.do import GenDoUseCase

    for cls in (
        GenDoUseCase,
        JournalRegenUseCase,
        LifePlanRegenUseCase,
        TimePlanRegenUseCase,
        TimePlanGenForTimePlanUseCase,
        ScheduleExternalSyncDoUseCase,
    ):
        assert cls.requires_license is True, cls.__name__
