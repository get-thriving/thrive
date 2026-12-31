// @vitest-environment node
import type { FrontDoorInfo } from "@jupiter/core/frontdoor";
import { AppCore } from "@jupiter/webapi-client";
import { describe, expect, it, vi } from "vitest";

const mocks = vi.hoisted(() => {
  process.env.WEBAPI_SERVER_HOST = "webapi";
  process.env.WEBAPI_SERVER_PORT = "8004";
  process.env.DOCS_URL = "https://docs.example.org";
  process.env.GOOGLE_MAPS_API_KEY = "maps-key";
  return {
    loadConfigProjectEnv: vi.fn(),
    logServiceStartupBanner: vi.fn(),
  };
});

vi.mock("@jupiter/core/config-server", () => ({
  GLOBAL_PROPERTIES: {},
  loadConfigProjectEnv: mocks.loadConfigProjectEnv,
  logServiceStartupBanner: mocks.logServiceStartupBanner,
  resolvePublishedUrl: () => "https://published.example.org",
}));

import {
  SERVICE_PROPERTIES,
  serverToClientServiceProperties,
} from "~/logic/config.server";

// Before the setup resets the mocks for the first test.
const configLoadedFrom = mocks.loadConfigProjectEnv.mock.calls;
const bannerFor = mocks.logServiceStartupBanner.mock.calls;

const FRONT_DOOR = { clientVersion: "1.2.3" } as FrontDoorInfo;

describe("the published site's config", () => {
  it("is read from the project's config and the environment", () => {
    expect(configLoadedFrom).toEqual([[`${process.cwd()}/Config.project`]]);
    expect(bannerFor).toEqual([["published"]]);
    expect(SERVICE_PROPERTIES).toEqual({
      webApiServerUrl: "http://webapi:8004",
      publishedUrl: "https://published.example.org",
      docsUrl: "https://docs.example.org",
      googleMapsApiKey: "maps-key",
    });
  });

  it("gives the browser what a guest sees, and no progress reporter", () => {
    expect(
      serverToClientServiceProperties(SERVICE_PROPERTIES, FRONT_DOOR),
    ).toEqual({
      appCore: AppCore.PUBLISHED,
      frontDoorInfo: FRONT_DOOR,
      webApiProgressReporterUrl: "",
      publishedUrl: "https://published.example.org",
      docsUrl: "https://docs.example.org",
      overdueInfoDays: 1,
      overdueWarningDays: 7,
      overdueDangerDays: 21,
      googleMapsApiKey: "maps-key",
    });
  });

  it.each(["", "  ", "FAKEFAKE"])(
    "gives the browser no maps key for %j",
    (key) => {
      expect(
        serverToClientServiceProperties(
          { ...SERVICE_PROPERTIES, googleMapsApiKey: key },
          FRONT_DOOR,
        ).googleMapsApiKey,
      ).toBeNull();
    },
  );

  it("gives the browser the maps key without spaces around it", () => {
    expect(
      serverToClientServiceProperties(
        { ...SERVICE_PROPERTIES, googleMapsApiKey: " k " },
        FRONT_DOOR,
      ).googleMapsApiKey,
    ).toBe("k");
  });
});
