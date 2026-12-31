"""A license in force in a deployment."""

import abc
from typing import Final

from jupiter.core.common.email_address import EmailAddress
from jupiter.core.licensing.access_state import AccessState
from jupiter.core.licensing.channel import LicenseChannel
from jupiter.core.licensing.grace_days import LicenseGraceDays
from jupiter.core.licensing.holder_kind import LicenseHolderKind
from jupiter.core.licensing.jti import LicenseJti
from jupiter.core.licensing.kid import LicenseKid
from jupiter.core.licensing.licensee_name import LicenseeName
from jupiter.core.licensing.seats import LicenseSeats
from jupiter.core.licensing.source import LicenseSource
from jupiter.core.licensing.status import LicenseStatus
from jupiter.core.licensing.token_text import LicenseTokenText
from jupiter.framework.base.entity_id import EntityId
from jupiter.framework.base.entity_name import EntityName
from jupiter.framework.base.timestamp import Timestamp
from jupiter.framework.context import DomainContext
from jupiter.framework.entity import (
    LeafSupportEntity,
    ParentLink,
    create_entity_action,
    entity,
    update_entity_action,
)
from jupiter.framework.realm.realm import DatabaseRealm, only_in_realm
from jupiter.framework.secure import secure_class
from jupiter.framework.storage.repository import (
    EntityAlreadyExistsError,
    EntityNotFoundError,
    LeafEntityRepository,
)

INITIAL_LICENSE_DAYS: Final[int] = 30
# What the initial license of an instance covers. A hosted one covers one user.
INITIAL_INSTANCE_LICENSE_SEATS: Final[int] = 5


@entity("LicenseDomain")
@secure_class
@only_in_realm(DatabaseRealm)
class License(LeafSupportEntity):
    """A license in force in a deployment: a signed token, and what it says.

    It sits under the license domain of the user it was installed for, which on
    hosted is who it is for. On an instance it sits under the license domain
    of the admin who uploaded it, and applies to everybody; if that user is
    removed, it moves to one who stays. It has no link into
    commerce: the `jti` is what ties it to the license that was issued.

    Only decisions are stored (`status`). Whether it is current, in grace or
    expired is worked out from its dates, when it is read.
    """

    license_domain: ParentLink
    holder_kind: LicenseHolderKind
    channel: LicenseChannel
    source: LicenseSource
    seats: LicenseSeats
    starts_at: Timestamp
    ends_at: Timestamp
    grace_days: LicenseGraceDays
    status: LicenseStatus
    # Not there for the initial license, which nobody signs.
    token: LicenseTokenText | None
    jti: LicenseJti
    kid: LicenseKid | None
    licensee_name: LicenseeName | None
    licensee_email: EmailAddress | None

    @staticmethod
    @create_entity_action
    def new_license(
        ctx: DomainContext,
        license_domain_ref_id: EntityId,
        holder_kind: LicenseHolderKind,
        channel: LicenseChannel,
        source: LicenseSource,
        seats: LicenseSeats,
        starts_at: Timestamp,
        ends_at: Timestamp,
        grace_days: LicenseGraceDays,
        token: LicenseTokenText,
        jti: LicenseJti,
        kid: LicenseKid,
        licensee_name: LicenseeName | None,
        licensee_email: EmailAddress | None,
    ) -> "License":
        """Install a signed license. It starts out active."""
        return License._create(
            ctx,
            name=EntityName(f"License {jti}"),
            license_domain=ParentLink(license_domain_ref_id),
            holder_kind=holder_kind,
            channel=channel,
            source=source,
            seats=seats,
            starts_at=starts_at,
            ends_at=ends_at,
            grace_days=grace_days,
            status=LicenseStatus.ACTIVE,
            token=token,
            jti=jti,
            kid=kid,
            licensee_name=licensee_name,
            licensee_email=licensee_email,
        )

    @staticmethod
    @create_entity_action
    def new_initial_license(
        ctx: DomainContext,
        license_domain_ref_id: EntityId,
        holder_kind: LicenseHolderKind,
    ) -> "License":
        """Give a user, or an instance, the license they start with.

        It covers 30 days from now, with no grace, and carries no signature. A
        user's covers one seat, an instance's a handful.
        """
        hosted = holder_kind == LicenseHolderKind.USER
        jti = LicenseJti.new_jti()
        return License._create(
            ctx,
            name=EntityName(f"License {jti}"),
            license_domain=ParentLink(license_domain_ref_id),
            holder_kind=holder_kind,
            channel=LicenseChannel.HOSTED if hosted else LicenseChannel.SELF_HOSTED,
            source=LicenseSource.INITIAL,
            seats=LicenseSeats(1 if hosted else INITIAL_INSTANCE_LICENSE_SEATS),
            starts_at=ctx.action_timestamp,
            ends_at=ctx.action_timestamp.add_minutes(INITIAL_LICENSE_DAYS * 24 * 60),
            grace_days=LicenseGraceDays(0),
            status=LicenseStatus.ACTIVE,
            token=None,
            jti=jti,
            kid=None,
            licensee_name=None,
            licensee_email=None,
        )

    @update_entity_action
    def supersede(self, ctx: DomainContext) -> "License":
        """A newer license takes its place."""
        return self._new_version(ctx, status=LicenseStatus.SUPERSEDED)

    @update_entity_action
    def revoke(self, ctx: DomainContext) -> "License":
        """Take it back, for example after a refund."""
        return self._new_version(ctx, status=LicenseStatus.REVOKED)

    @update_entity_action
    def move_to(self, ctx: DomainContext, license_domain_ref_id: EntityId) -> "License":
        """Keep it under another license domain, when the one it is under goes."""
        return self._new_version(ctx, license_domain=ParentLink(license_domain_ref_id))

    @property
    def grace_ends_at(self) -> Timestamp:
        """When the grace period after the license ends is over."""
        return self.ends_at.add_minutes(self.grace_days.the_days * 24 * 60)

    def access_state_at(self, right_now: Timestamp) -> AccessState | None:
        """What this license gives at the time, or None if it is not in force.

        The initial license gives a trial.

        It is not in force before it starts, after its grace period, or when it
        was superseded or revoked.
        """
        if self.status != LicenseStatus.ACTIVE:
            return None
        if right_now < self.starts_at:
            return None
        if right_now < self.ends_at:
            if self.source == LicenseSource.INITIAL:
                return AccessState.TRIAL
            return AccessState.LICENSED
        if right_now < self.grace_ends_at:
            return AccessState.GRACE
        return None


class LicenseNotFoundError(EntityNotFoundError):
    """Error raised when a license is not found."""


class LicenseAlreadyExistsError(EntityAlreadyExistsError):
    """Error raised when a license already exists."""


class LicenseRepository(LeafEntityRepository[License], abc.ABC):
    """A repository for licenses."""

    @abc.abstractmethod
    async def find_all_for_holder(
        self,
        holder_kind: LicenseHolderKind,
        license_domain_ref_id: EntityId | None = None,
        *,
        only_active: bool = False,
    ) -> list[License]:
        """The licenses for a kind of holder, newest first.

        With a license domain it looks only under that one, as hosted does for
        the acting user. Without, it looks under all of them, as an instance does.
        With `only_active` it leaves out the superseded and revoked ones.
        """

    @abc.abstractmethod
    async def find_by_jti(self, jti: LicenseJti) -> License | None:
        """The license with this `jti`, if there is one."""
