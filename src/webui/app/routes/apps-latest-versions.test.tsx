// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { AppDistribution } from "@jupiter/webapi-client";
import { VERSION_HEADER } from "@jupiter/core/infra/names";

import { loader } from "~/routes/apps-latest-versions";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

vi.mock("@jupiter/core/config-server", () => ({
  GLOBAL_PROPERTIES: {
    version: "1.2.3",
    appsStorageUrl: "https://apps.example.com",
    macStoreUrl: "https://mac.store/thrive",
    appStoreUrl: "https://app.store/thrive",
    googlePlayStoreUrl: "https://play.store/thrive",
  },
}));

const PATH = "/apps-latest-versions";

function latest(distribution: string) {
  return loader(loaderArgs(`${PATH}?distribution=${distribution}`));
}

describe("the latest version of each app", () => {
  it("opens the web app, saying which version it is", async () => {
    const response = (await latest(AppDistribution.WEB)) as Response;

    expect(response.headers.get("Location")).toBe("/app/workspace");
    expect(response.headers.get(VERSION_HEADER)).toBe("1.2.3");
  });

  it.each([
    [
      AppDistribution.MAC_WEB,
      "https://apps.example.com/v1.2.3/Thrive-1.2.3-universal.dmg",
    ],
    [AppDistribution.MAC_STORE, "https://mac.store/thrive"],
    [AppDistribution.APP_STORE, "https://app.store/thrive"],
    [AppDistribution.GOOGLE_PLAY_STORE, "https://play.store/thrive"],
  ])("sends %s to where it is had", async (distribution, to) => {
    expect(locationOf(await latest(distribution))).toBe(to);
  });

  it("has no app for the API", async () => {
    await expect(latest(AppDistribution.API)).rejects.toMatchObject({
      status: 404,
    });
  });

  it("refuses a distribution that is not one", async () => {
    await expect(latest("floppy")).rejects.toMatchObject({ status: 400 });
  });
});
