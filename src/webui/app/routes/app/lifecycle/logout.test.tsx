// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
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
  it.each([
    ["opened", () => loader(loaderArgs("/app/lifecycle/logout"))],
    ["posted to", () => action(actionArgs("/app/lifecycle/logout", {}))],
  ])("logs out when %s", async (_how, logout) => {
    expect(locationOf(await logout())).toBe("/app/lifecycle/login/local/login");
  });
});
