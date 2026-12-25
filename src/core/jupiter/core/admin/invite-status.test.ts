import { InviteStatus } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { canRevokeInvite, inviteStatusName } from "#/core/admin/invite-status";

describe("invite statuses", () => {
  it("names each status", () => {
    expect(Object.values(InviteStatus).map(inviteStatusName)).toEqual([
      "Pending",
      "Used",
      "Expired",
      "Revoked",
    ]);
  });

  it("revokes only a pending invite", () => {
    expect(Object.values(InviteStatus).filter(canRevokeInvite)).toEqual([
      InviteStatus.PENDING,
    ]);
  });
});
