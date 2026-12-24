"""An invite to sign up on an instance, for one email address."""

import abc
from typing import Final, assert_never

from jupiter.core.admin.invite_external_id import InviteExternalId
from jupiter.core.admin.invite_note import InviteNote
from jupiter.core.admin.invite_status import InviteStatus
from jupiter.core.common.email_address import EmailAddress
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
from jupiter.framework.errors import InputValidationError
from jupiter.framework.storage.repository import (
    EntityAlreadyExistsError,
    EntityNotFoundError,
    LeafEntityRepository,
)

INVITE_EXPIRES_IN_DAYS: Final[int] = 30


@entity("AdminDomain")
class Invite(LeafSupportEntity):
    """An invite to sign up on an instance, for one email address.

    It sits under the admin domain of the admin who sent it, which is who it
    was sent by. It is not in any workspace: it belongs to the instance, and
    any of its admins deals with it. Revoking one archives it.
    """

    admin_domain: ParentLink
    # What the link of the invite carries. Hard to guess, unlike the ref id.
    external_id: InviteExternalId
    email_address: EmailAddress
    note: InviteNote | None
    expires_time: Timestamp
    # Set when someone signs up with the invite, which is what uses it up.
    used_by_user_ref_id: EntityId | None

    @staticmethod
    @create_entity_action
    def new_invite(
        ctx: DomainContext,
        admin_domain_ref_id: EntityId,
        email_address: EmailAddress,
        note: InviteNote | None,
    ) -> "Invite":
        """Create an invite, good for a while from now."""
        return Invite._create(
            ctx,
            name=EntityName(f"Invite for {email_address}"),
            admin_domain=ParentLink(admin_domain_ref_id),
            external_id=InviteExternalId.new_external_id(),
            email_address=email_address,
            note=note,
            expires_time=ctx.action_timestamp.add_minutes(
                INVITE_EXPIRES_IN_DAYS * 24 * 60
            ),
            used_by_user_ref_id=None,
        )

    @update_entity_action
    def mark_used(self, ctx: DomainContext, user_ref_id: EntityId) -> "Invite":
        """Use the invite up, as the given user signed up with it."""
        self.check_can_be_used(ctx.action_timestamp)
        return self._new_version(ctx, used_by_user_ref_id=user_ref_id)

    def check_can_be_used(self, right_now: Timestamp) -> None:
        """Fail, saying why, if the invite can't be signed up with at the time."""
        status = self.status_at(right_now)
        match status:
            case InviteStatus.PENDING:
                return
            case InviteStatus.USED:
                raise InputValidationError("This invite was already used.")
            case InviteStatus.EXPIRED:
                raise InputValidationError("This invite has expired.")
            case InviteStatus.REVOKED:
                raise InputValidationError("This invite was revoked.")
            case _:
                assert_never(status)

    def status_at(self, right_now: Timestamp) -> InviteStatus:
        """Where this invite is in its life at the given time."""
        if self.used_by_user_ref_id is not None:
            return InviteStatus.USED
        if self.archived:
            return InviteStatus.REVOKED
        if right_now >= self.expires_time:
            return InviteStatus.EXPIRED
        return InviteStatus.PENDING


class InviteNotFoundError(EntityNotFoundError):
    """Error raised when an invite is not found."""


class InviteAlreadyExistsError(EntityAlreadyExistsError):
    """Error raised when an invite already exists."""


class InviteRepository(LeafEntityRepository[Invite], abc.ABC):
    """A repository for invites."""

    @abc.abstractmethod
    async def load_by_external_id(
        self, external_id: InviteExternalId, allow_archived: bool = False
    ) -> Invite:
        """Load the invite a link carries the id of."""
