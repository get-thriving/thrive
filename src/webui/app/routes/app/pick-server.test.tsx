// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { loadFrontDoorInfo } from "@jupiter/core/frontdoor.server";

import { loader } from "~/routes/app/pick-server";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

vi.mock("@jupiter/core/config-server", () => ({
  GLOBAL_PROPERTIES: { version: "1.2.3" },
}));
vi.mock("@jupiter/core/frontdoor.server", () => ({
  loadFrontDoorInfo: vi.fn(),
}));

const PATH = "/app/pick-server";

describe("picking the server", () => {
  it("is for a shell that can pick a local server", async () => {
    vi.mocked(loadFrontDoorInfo).mockResolvedValue({
      appShell: "desktop-electron",
      shellFeatures: ["local-picker"],
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({
      appShell: "desktop-electron",
    });
  });

  it("sends any other shell on to the workspace", async () => {
    vi.mocked(loadFrontDoorInfo).mockResolvedValue({
      appShell: "browser",
    } as never);

    expect(locationOf(await loader(loaderArgs(PATH)))).toBe("/app/workspace");
  });
});
