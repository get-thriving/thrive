// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { locationOf } from "@jupiter/core/testing/route-cases";

import { action, loader } from "~/routes/app/lifecycle/logout";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: {
    sessionCookieSecure: true,
    sessionCookieSecret: "test-secret",
  },
}));

describe("the logout page", () => {
  it("logs out when posted to", async () => {
    const response = await action(actionArgs("/app/lifecycle/logout", {}));

    expect(locationOf(response)).toBe("/app/lifecycle/login/local/login");
    expect(response.headers.get("Set-Cookie")).toMatch(/Max-Age=0|Expires=/u);
  });

  it("logs no one out when only opened", async () => {
    const response = await loader();

    expect(locationOf(response)).toBe("/app/workspace");
    expect(response.headers.get("Set-Cookie")).toBeNull();
  });
});
