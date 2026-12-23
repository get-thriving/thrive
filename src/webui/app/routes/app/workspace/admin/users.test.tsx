// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/app/workspace/admin/users";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/admin/users";

function withLicense(info: Record<string, unknown>) {
  apiClient.admin.adminFindUsers.mockResolvedValue({
    users: [{ ref_id: "ada" }],
  } as never);
  apiClient.admin.adminFindInvites.mockResolvedValue({
    invites: [{ ref_id: "i" }],
  } as never);
  apiClient.admin.adminLoadLicenseInfo.mockResolvedValue({
    seats_used: 2,
    ...info,
  } as never);
}

describe("the instance's users", () => {
  it("loads the users, the invites and the seats the access allows", async () => {
    withLicense({ access: { seats: 5 }, current: { seats: 9 } });

    expect(await loader(loaderArgs(PATH))).toEqual({
      users: [{ ref_id: "ada" }],
      invites: [{ ref_id: "i" }],
      seatsUsed: 2,
      seats: 5,
    });
  });

  it.each([
    [{ access: {}, current: { seats: 9 } }, 9],
    [{ access: {}, current: null }, null],
  ])(
    "falls back on the current license's seats, then none: %j",
    async (info, seats) => {
      withLicense(info);

      expect(await loader(loaderArgs(PATH))).toMatchObject({ seats });
    },
  );
});
