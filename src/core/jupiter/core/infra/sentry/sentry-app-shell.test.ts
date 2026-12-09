import { AppDistribution, AppPlatform, AppShell } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { appShellTags } from "#/core/infra/sentry/sentry-app-shell";

describe("appShellTags", () => {
  it("says which app, on what, from where, and which version", () => {
    expect(
      appShellTags({
        clientVersion: "1.3.3",
        appShell: AppShell.DESKTOP_ELECTRON,
        appPlatform: AppPlatform.DESKTOP_MACOS,
        appDistribution: AppDistribution.MAC_WEB,
        initialWindowWidth: 1400,
        shellFeatures: ["local-picker"],
      }),
    ).toEqual({
      app_shell: AppShell.DESKTOP_ELECTRON,
      app_platform: AppPlatform.DESKTOP_MACOS,
      app_distribution: AppDistribution.MAC_WEB,
      client_version: "1.3.3",
    });
  });
});
