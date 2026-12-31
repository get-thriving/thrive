import { InviteStatus } from "@jupiter/webapi-client";

export function inviteStatusName(status: InviteStatus): string {
  switch (status) {
    case InviteStatus.PENDING:
      return "Pending";
    case InviteStatus.USED:
      return "Used";
    case InviteStatus.EXPIRED:
      return "Expired";
    case InviteStatus.REVOKED:
      return "Revoked";
  }
}

// Only a pending invite can be revoked, or signed up with.
export function canRevokeInvite(status: InviteStatus): boolean {
  return status === InviteStatus.PENDING;
}
