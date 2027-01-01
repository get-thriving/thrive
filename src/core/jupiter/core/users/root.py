"""A user of jupiter."""

import abc
import functools
from collections.abc import Iterable

import pendulum
from jupiter.core.admin.domain import AdminDomain
from jupiter.core.auth.auth_method import UserAuthMethod
from jupiter.core.auth.sub.apple.root import AuthApple
from jupiter.core.auth.sub.email_verification.root import EmailVerificationAttempt
from jupiter.core.auth.sub.google.root import AuthGoogle
from jupiter.core.auth.sub.local.root import AuthLocal
from jupiter.core.common.email_address import EmailAddress
from jupiter.core.common.time_in_day import TimeInDay
from jupiter.core.common.timezone import UTC, Timezone
from jupiter.core.features import (
    UserFeature,
    UserFeatureFlags,
    UserFeatureFlagsControls,
)
from jupiter.core.gamification.score_log import ScoreLog
from jupiter.core.licensing.domain import LicenseDomain
from jupiter.core.machine_access.domain import MachineAccessDomain
from jupiter.core.notifications.notification_log_entry import NotificationLogEntry
from jupiter.core.notifications.notification_settings import NotificationSettings
from jupiter.core.users.avatar import Avatar
from jupiter.core.users.category import UserCategory
from jupiter.core.users.name import UserName
from jupiter.core.users.role import UserRole
from jupiter.core.users.sub.device.root import Device
from jupiter.core.users.sub.web_ui_settings.root import WebUiSettings
from jupiter.core.users.user_light import UserLight
from jupiter.framework.base.adate import ADate
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    ContainsAtMostOne,
    ContainsMany,
    ContainsOne,
    IsRefId,
    RootEntity,
    create_entity_action,
    entity,
    update_entity_action,
)
from jupiter.framework.record import ContainsManyRecords
from jupiter.framework.storage.repository import (
    EntityAlreadyExistsError,
    EntityNotFoundError,
    RootEntityRepository,
)
from jupiter.framework.update_action import UpdateAction


@functools.cache
def _zone(name: str) -> pendulum.Timezone:
    """A time zone, which is otherwise read from its file each time it is used."""
    return pendulum.timezone(name)


@entity
class User(RootEntity):
    """A user of jupiter."""

    category: UserCategory
    role: UserRole
    email_address: EmailAddress
    name: UserName
    # The picture the user chose, or None for the one generated from their name.
    avatar_image_ref_id: EntityId | None
    timezone: Timezone
    feature_flags: UserFeatureFlags
    auth_sign_up_method: UserAuthMethod
    verified: bool

    auth_local = ContainsAtMostOne(AuthLocal, user_ref_id=IsRefId())
    auth_google = ContainsAtMostOne(AuthGoogle, user_ref_id=IsRefId())
    auth_apple = ContainsAtMostOne(AuthApple, user_ref_id=IsRefId())
    score_log = ContainsOne(ScoreLog, user_ref_id=IsRefId())
    admin_domain = ContainsOne(AdminDomain, user_ref_id=IsRefId())
    license_domain = ContainsOne(LicenseDomain, user_ref_id=IsRefId())
    web_ui_settings = ContainsOne(WebUiSettings, user_ref_id=IsRefId())
    machine_access_domain = ContainsOne(MachineAccessDomain, user_ref_id=IsRefId())
    email_verification_attempts = ContainsMany(
        EmailVerificationAttempt, user_ref_id=IsRefId()
    )
    devices = ContainsMany(Device, user_ref_id=IsRefId())
    notification_settings = ContainsOne(NotificationSettings, user_ref_id=IsRefId())
    notification_log = ContainsManyRecords(NotificationLogEntry, user_ref_id=IsRefId())

    @staticmethod
    @create_entity_action
    def new_standard_user_local(
        ctx: DomainContext,
        role: UserRole,
        email_address: EmailAddress,
        name: UserName,
        feature_flag_controls: UserFeatureFlagsControls,
        feature_flags: UserFeatureFlags,
        verified: bool,
    ) -> "User":
        """Create a new user."""
        return User._create(
            ctx,
            category=UserCategory.STANDARD,
            role=role,
            email_address=email_address,
            name=name,
            avatar_image_ref_id=None,
            timezone=UTC,
            feature_flags=feature_flag_controls.validate_and_complete(
                feature_flags_delta=feature_flags, current_feature_flags={}
            ),
            auth_sign_up_method=UserAuthMethod.LOCAL,
            verified=verified,
        )

    @staticmethod
    @create_entity_action
    def new_app_store_review_user(
        ctx: DomainContext,
        role: UserRole,
        email_address: EmailAddress,
        name: UserName,
        feature_flag_controls: UserFeatureFlagsControls,
    ) -> "User":
        """Create a new user."""
        return User._create(
            ctx,
            category=UserCategory.APP_STORE_REVIEW,
            role=role,
            email_address=email_address,
            name=name,
            avatar_image_ref_id=None,
            timezone=UTC,
            feature_flags=feature_flag_controls.validate_and_complete(
                feature_flags_delta={}, current_feature_flags={}
            ),
            auth_sign_up_method=UserAuthMethod.LOCAL,
            verified=False,
        )

    @staticmethod
    @create_entity_action
    def new_standard_user_google(
        ctx: DomainContext,
        role: UserRole,
        email_address: EmailAddress,
        name: UserName,
        feature_flag_controls: UserFeatureFlagsControls,
        feature_flags: UserFeatureFlags,
        verified: bool,
    ) -> "User":
        """Create a new user with Google authentication."""
        return User._create(
            ctx,
            category=UserCategory.STANDARD,
            role=role,
            email_address=email_address,
            name=name,
            avatar_image_ref_id=None,
            timezone=UTC,
            feature_flags=feature_flag_controls.validate_and_complete(
                feature_flags_delta=feature_flags, current_feature_flags={}
            ),
            auth_sign_up_method=UserAuthMethod.GOOGLE,
            verified=verified,
        )

    @staticmethod
    @create_entity_action
    def new_standard_user_apple(
        ctx: DomainContext,
        role: UserRole,
        email_address: EmailAddress,
        name: UserName,
        feature_flag_controls: UserFeatureFlagsControls,
        feature_flags: UserFeatureFlags,
        verified: bool,
    ) -> "User":
        """Create a new user with Apple authentication."""
        return User._create(
            ctx,
            category=UserCategory.STANDARD,
            role=role,
            email_address=email_address,
            name=name,
            avatar_image_ref_id=None,
            timezone=UTC,
            feature_flags=feature_flag_controls.validate_and_complete(
                feature_flags_delta=feature_flags, current_feature_flags={}
            ),
            auth_sign_up_method=UserAuthMethod.APPLE,
            verified=verified,
        )

    @update_entity_action
    def mark_verified(self, ctx: DomainContext) -> "User":
        """Mark the user's email as verified."""
        return self._new_version(ctx, verified=True)

    @update_entity_action
    def promote_to_admin(self, ctx: DomainContext) -> "User":
        """Make the user an admin."""
        return self._new_version(ctx, role=UserRole.ADMIN)

    @update_entity_action
    def sync_google_profile(
        self,
        ctx: DomainContext,
        name: UserName,
        email_address: EmailAddress,
    ) -> "User":
        """Update profile fields from a Google account sync."""
        return self._new_version(
            ctx,
            name=name,
            email_address=email_address,
        )

    @update_entity_action
    def update(
        self,
        ctx: DomainContext,
        name: UpdateAction[UserName],
        timezone: UpdateAction[Timezone],
    ) -> "User":
        """Update properties of the user."""
        return self._new_version(
            ctx,
            name=name.or_else(self.name),
            timezone=timezone.or_else(self.timezone),
        )

    @update_entity_action
    def change_avatar(
        self, ctx: DomainContext, avatar_image_ref_id: EntityId | None
    ) -> "User":
        """Show another picture, or go back to the one generated from the name."""
        return self._new_version(ctx, avatar_image_ref_id=avatar_image_ref_id)

    @update_entity_action
    def change_feature_flags(
        self,
        ctx: DomainContext,
        feature_flag_controls: UserFeatureFlagsControls,
        feature_flags: UserFeatureFlags,
    ) -> "User":
        """Change the feature settings for this user."""
        return self._new_version(
            ctx,
            feature_flags=feature_flag_controls.validate_and_complete(
                feature_flags_delta=feature_flags,
                current_feature_flags=self.feature_flags,
            ),
        )

    @property
    def generated_avatar(self) -> Avatar:
        """The picture drawn from the user's name, for when they have not chosen one."""
        return Avatar.from_user_name(self.name)

    def local_date(self, when: Timestamp) -> ADate:
        """The day it is for the user at a moment."""
        return ADate.from_date(when.value.in_timezone(_zone(str(self.timezone))).date())

    def local_time(self, when: Timestamp) -> TimeInDay:
        """What the clock says for the user at a moment."""
        there = when.value.in_timezone(_zone(str(self.timezone)))
        return TimeInDay(there.hour, there.minute)

    def end_of_local_day(self, when: Timestamp) -> Timestamp:
        """The midnight that ends the day it is for the user at a moment."""
        there = when.value.in_timezone(_zone(str(self.timezone)))
        return Timestamp.from_date_and_time(there.add(days=1).start_of("day"))

    def is_feature_available(self, feature: UserFeature) -> bool:
        """Check if a feature is available for this user."""
        return self.feature_flags[feature]

    @property
    def should_go_through_onboarding_flow(self) -> bool:
        """Return whether the user should go through the onboarding flow."""
        return self.category == UserCategory.STANDARD


class UserAlreadyExistsError(EntityAlreadyExistsError):
    """Error raised when a user already exists."""


class UserAlreadyExistsButIsArchivedError(EntityAlreadyExistsError):
    """Error raised when a user already exists but is archived."""


class UserNotFoundError(EntityNotFoundError):
    """Error raised when a user does not exist."""


class UserEmailAlreadyVerifiedError(Exception):
    """Error raised when the user's email is already verified."""


class UserRepository(RootEntityRepository[User], abc.ABC):
    """A repository for users."""

    @abc.abstractmethod
    async def has_any(self) -> bool:
        """Whether there is any user at all, archived ones included."""

    @abc.abstractmethod
    async def load_by_email_address(self, email_address: EmailAddress) -> User:
        """Load a user given their email address."""

    @abc.abstractmethod
    async def find_all_light_by_ref_ids(
        self,
        ref_ids: Iterable[EntityId],
    ) -> list[UserLight]:
        """Load lightweight user summaries for the given ref ids."""

    @abc.abstractmethod
    async def search_by_name_or_email(
        self,
        query: str,
        limit: int,
        *,
        exclude_ref_ids: Iterable[EntityId] | None = None,
    ) -> list[User]:
        """Find unarchived users whose name or email matches a prefix of ``query``."""
