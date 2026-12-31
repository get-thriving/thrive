// @vitest-environment node
import type { FrontDoorInfo } from "@jupiter/core/frontdoor";
import { AppCore } from "@jupiter/webapi-client";
import { describe, expect, it, vi } from "vitest";

import {
  SERVICE_PROPERTIES,
  serverToClientServiceProperties,
} from "~/logic/config.server";

const mocks = vi.hoisted(() => {
  Object.assign(process.env, {
    WEBAPI_SERVER_HOST: "webapi",
    WEBAPI_SERVER_PORT: "8004",
    WEBAPI_PROGRESS_REPORTER_URL: "wss://webapi.example.org/progress",
    WEBAPI_URL: "https://webapi.example.org",
    API_URL: "https://api.example.org",
    MCP_URL: "https://mcp.example.org",
    DOCS_URL: "https://docs.example.org",
    PWA_START_URL: "/app",
    SESSION_COOKIE_SECURE: "true",
    SESSION_COOKIE_SECRET: "secret",
    INBOX_TASKS_TO_ASK_FOR_GC: "30",
    OVERDUE_INFO_DAYS: "2",
    OVERDUE_WARNING_DAYS: "5",
    OVERDUE_DANGER_DAYS: "10",
    GOOGLE_MAPS_API_KEY: "FAKEFAKE",
    GOOGLE_CLIENT_ID: "web-client",
    GOOGLE_IOS_CLIENT_ID: "ios-client",
  });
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
  resolveWebUiUrl: () => "https://app.example.org",
}));

// Before the setup resets the mocks for the first test.
const configLoadedFrom = mocks.loadConfigProjectEnv.mock.calls;
const bannerFor = mocks.logServiceStartupBanner.mock.calls;

const FRONT_DOOR = { clientVersion: "1.2.3" } as FrontDoorInfo;

describe("the WebUI's config", () => {
  it("is read from the project's config and the environment", () => {
    expect(configLoadedFrom).toEqual([[`${process.cwd()}/Config.project`]]);
    expect(bannerFor).toEqual([["webui"]]);
    expect(SERVICE_PROPERTIES).toEqual({
      webApiServerUrl: "http://webapi:8004",
      webApiProgressReporterUrl: "wss://webapi.example.org/progress",
      webApiUrl: "https://webapi.example.org",
      apiUrl: "https://api.example.org",
      mcpUrl: "https://mcp.example.org",
      webUiUrl: "https://app.example.org",
      publishedUrl: "https://published.example.org",
      docsUrl: "https://docs.example.org",
      pwaStartUrl: "/app",
      sessionCookieSecure: true,
      sessionCookieSecret: "secret",
      inboxTasksToAskForGC: 30,
      overdueInfoDays: 2,
      overdueWarningDays: 5,
      overdueDangerDays: 10,
      googleMapsApiKey: "FAKEFAKE",
      googleClientId: "web-client",
      googleIosClientId: "ios-client",
    });
  });

  it("gives the browser none of the server's secrets", () => {
    const client = serverToClientServiceProperties(
      SERVICE_PROPERTIES,
      FRONT_DOOR,
    );

    expect(client).toEqual({
      appCore: AppCore.WEBUI,
      frontDoorInfo: FRONT_DOOR,
      webApiProgressReporterUrl: "wss://webapi.example.org/progress",
      webApiUrl: "https://webapi.example.org",
      apiUrl: "https://api.example.org",
      mcpUrl: "https://mcp.example.org",
      webUiUrl: "https://app.example.org",
      publishedUrl: "https://published.example.org",
      docsUrl: "https://docs.example.org",
      inboxTasksToAskForGC: 30,
      overdueInfoDays: 2,
      overdueWarningDays: 5,
      overdueDangerDays: 10,
      googleMapsApiKey: null,
      nativeSignIn: {
        googleWebClientId: "web-client",
        googleIosClientId: "ios-client",
      },
    });
    expect(JSON.stringify(client)).not.toContain("secret");
  });

  it("gives the browser a real maps key without spaces around it", () => {
    expect(
      serverToClientServiceProperties(
        { ...SERVICE_PROPERTIES, googleMapsApiKey: " k " },
        FRONT_DOOR,
      ).googleMapsApiKey,
    ).toBe("k");
  });

  it("does not send the session cookie over plain HTTP unless told to", async () => {
    process.env.SESSION_COOKIE_SECURE = "yes";
    vi.resetModules();

    const reloaded = await import("~/logic/config.server");

    expect(reloaded.SERVICE_PROPERTIES.sessionCookieSecure).toBe(false);
  });
});
