"""Tests for a user, how they come to be and what they can change."""

from collections.abc import Callable

import pytest
from jupiter.core.auth.auth_method import UserAuthMethod
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.common.timezone import UTC, Timezone
from jupiter.core.features import (
    FeatureControl,
    UserFeature,
    UserFeatureFlags,
    UserFeatureFlagsControls,
)
from jupiter.core.testing.domain_context import make_domain_context
from jupiter.core.users.avatar import Avatar
from jupiter.core.users.category import UserCategory
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.root import User
from jupiter.core.users.testing.builders import local_user
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.context import DomainContext
from jupiter.framework.errors import InputValidationError
from jupiter.framework.testing.fixed_time_provider import DEFAULT_TEST_TIME
from jupiter.framework.update_action import UpdateAction

_USER_CONTROLLED = UserFeatureFlagsControls(
    {UserFeature.GAMIFICATION: FeatureControl.USER}
)
_ALWAYS_ON = UserFeatureFlagsControls(
    {UserFeature.GAMIFICATION: FeatureControl.ALWAYS_ON}
)
_ALWAYS_OFF = UserFeatureFlagsControls(
    {UserFeature.GAMIFICATION: FeatureControl.ALWAYS_OFF_TECH}
)
_EMAIL = EmailAddress("ada@example.com")
_NAME = UserName("Ada")

_NewStandardUser = Callable[
    [
        DomainContext,
        UserRole,
        EmailAddress,
        UserName,
        UserFeatureFlagsControls,
        UserFeatureFlags,
        bool,
    ],
    User,
]

_STANDARD_SIGN_UPS: list[tuple[_NewStandardUser, UserAuthMethod]] = [
    (User.new_standard_user_local, UserAuthMethod.LOCAL),
    (User.new_standard_user_google, UserAuthMethod.GOOGLE),
    (User.new_standard_user_apple, UserAuthMethod.APPLE),
]


@pytest.mark.parametrize(("new_user", "method"), _STANDARD_SIGN_UPS)
def test_a_standard_user_starts_with_what_they_signed_up_with(
    new_user: _NewStandardUser, method: UserAuthMethod
) -> None:
    """Each way of signing up gives a standard user, in UTC, with no picture."""
    user = new_user(
        make_domain_context(),
        UserRole.ADMIN,
        _EMAIL,
        _NAME,
        _USER_CONTROLLED,
        {UserFeature.GAMIFICATION: True},
        True,
    )

    assert user.category == UserCategory.STANDARD
    assert user.role == UserRole.ADMIN
    assert user.email_address == _EMAIL
    assert user.name == _NAME
    assert user.avatar_image_ref_id is None
    assert user.timezone == UTC
    assert user.feature_flags == {UserFeature.GAMIFICATION: True}
    assert user.auth_sign_up_method == method
    assert user.verified
    assert user.created_time == DEFAULT_TEST_TIME
    assert user.should_go_through_onboarding_flow


@pytest.mark.parametrize(("new_user", "method"), _STANDARD_SIGN_UPS)
def test_a_standard_user_cannot_have_a_feature_the_controls_forbid(
    new_user: _NewStandardUser, method: UserAuthMethod
) -> None:
    """The controls say what may be turned on."""
    with pytest.raises(InputValidationError, match="gamification"):
        new_user(
            make_domain_context(),
            UserRole.STANDARD,
            _EMAIL,
            _NAME,
            _ALWAYS_OFF,
            {UserFeature.GAMIFICATION: True},
            False,
        )


def test_an_app_store_review_user_is_unverified_and_skips_onboarding() -> None:
    """The reviewers' account is set up by hand, with the standard flags."""
    user = User.new_app_store_review_user(
        make_domain_context(), UserRole.STANDARD, _EMAIL, _NAME, _ALWAYS_ON
    )

    assert user.category == UserCategory.APP_STORE_REVIEW
    assert user.auth_sign_up_method == UserAuthMethod.LOCAL
    assert not user.verified
    assert user.feature_flags == {UserFeature.GAMIFICATION: True}
    assert not user.should_go_through_onboarding_flow


def test_marking_verified_and_promoting() -> None:
    """Each changes its own thing, at the time it is done."""
    user = local_user("1")
    later = make_domain_context(DEFAULT_TEST_TIME.add_minutes(5))

    unverified = User.new_standard_user_local(
        make_domain_context(),
        UserRole.STANDARD,
        _EMAIL,
        _NAME,
        _USER_CONTROLLED,
        {},
        False,
    )
    verified = unverified.mark_verified(later)
    promoted = user.promote_to_admin(later)

    assert verified.verified
    assert verified.last_modified_time == later.action_timestamp
    assert promoted.role == UserRole.ADMIN
    assert user.role == UserRole.STANDARD


def test_syncing_from_google_changes_name_and_address() -> None:
    """The profile on the Google side wins."""
    user = local_user("1").sync_google_profile(
        make_domain_context(),
        name=UserName("Ada L."),
        email_address=EmailAddress("ada.l@example.com"),
    )

    assert str(user.name) == "Ada L."
    assert str(user.email_address) == "ada.l@example.com"


def test_update_changes_only_what_is_asked() -> None:
    """Do-nothing leaves the property as it was."""
    user = local_user("1")

    renamed = user.update(
        make_domain_context(),
        name=UpdateAction.change_to(UserName("Grace")),
        timezone=UpdateAction.do_nothing(),
    )
    moved = user.update(
        make_domain_context(),
        name=UpdateAction.do_nothing(),
        timezone=UpdateAction.change_to(Timezone("Europe/Bucharest")),
    )

    assert (str(renamed.name), renamed.timezone) == ("Grace", UTC)
    assert (str(moved.name), str(moved.timezone)) == ("Ada", "Europe/Bucharest")


def test_the_day_is_the_one_in_the_time_zone_of_the_user() -> None:
    """It can be the one before or the one after that of the server."""
    late = Timestamp.from_components(2026, 6, 15, 23, 30)
    early = Timestamp.from_components(2026, 6, 15, 0, 30)

    def day(timezone: str, when: Timestamp) -> str:
        user = local_user("1").update(
            make_domain_context(),
            name=UpdateAction.do_nothing(),
            timezone=UpdateAction.change_to(Timezone(timezone)),
        )
        return str(user.local_date(when))

    assert day("Europe/London", late) == "2026-06-16"
    assert day("America/New_York", early) == "2026-06-14"
    assert day("UTC", late) == "2026-06-15"


def test_the_clock_and_the_end_of_the_day_are_the_users() -> None:
    """Also on the day the clocks go forward, which is an hour short."""
    user = local_user("1").update(
        make_domain_context(),
        name=UpdateAction.do_nothing(),
        timezone=UpdateAction.change_to(Timezone("America/New_York")),
    )

    evening = Timestamp.from_components(2026, 6, 16, 1, 30)
    assert user.local_time(evening) == TimeInDay(21, 30)
    assert user.end_of_local_day(evening) == Timestamp.from_components(
        2026, 6, 16, 4, 0
    )

    # Right after midnight on the 8th of March, when there are 23 hours to go.
    short_day = Timestamp.from_components(2026, 3, 8, 5, 0)
    assert user.end_of_local_day(short_day) == Timestamp.from_components(
        2026, 3, 9, 4, 0
    )


def test_changing_the_avatar_and_going_back() -> None:
    """A picture is pointed at, and None is the one drawn from the name."""
    user = local_user("1")

    with_picture = user.change_avatar(make_domain_context(), EntityId("42"))
    without = with_picture.change_avatar(make_domain_context(), None)

    assert with_picture.avatar_image_ref_id == EntityId("42")
    assert without.avatar_image_ref_id is None
    assert user.generated_avatar == Avatar.from_user_name(user.name)


def test_changing_flags_keeps_what_is_not_mentioned_and_checks_the_rest() -> None:
    """Flags change through the controls."""
    user = local_user("1")

    off = user.change_feature_flags(
        make_domain_context(), _USER_CONTROLLED, {UserFeature.GAMIFICATION: False}
    )
    kept = off.change_feature_flags(make_domain_context(), _USER_CONTROLLED, {})

    assert not off.is_feature_available(UserFeature.GAMIFICATION)
    assert not kept.is_feature_available(UserFeature.GAMIFICATION)
    with pytest.raises(InputValidationError):
        off.change_feature_flags(
            make_domain_context(), _ALWAYS_ON, {UserFeature.GAMIFICATION: False}
        )
