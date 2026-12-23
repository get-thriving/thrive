// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { locationOf } from "@jupiter/core/testing/route-cases";

import { loader } from "~/routes/app/workspace/admin/index";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the admin section's front page", () => {
  it("opens the users", async () => {
    expect(locationOf(await loader())).toBe("/app/workspace/admin/users");
  });
});
