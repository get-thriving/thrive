import { AccessRequestStatus } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { accessRequestStatusName } from "#/core/common/sub/access/sub/request/status";

describe("accessRequestStatusName", () => {
  it("names each status", () => {
    expect(accessRequestStatusName(AccessRequestStatus.REQUESTED)).toBe(
      "Requested",
    );
    expect(accessRequestStatusName(AccessRequestStatus.ACCEPTED)).toBe(
      "Accepted",
    );
    expect(accessRequestStatusName(AccessRequestStatus.REJECTED)).toBe(
      "Rejected",
    );
  });
});
