import { AppDistribution, AppPlatform, AppShell } from "@jupiter/webapi-client";
import * as Sentry from "@sentry/react-router";
import { afterEach, describe, expect, it } from "vitest";

import {
  appShellTags,
  clearBrowserIdentity,
  tagBrowserWithIdentity,
  tagRequestWithIdentity,
} from "#/core/infra/telemetry/sentry/sentry-tags";

const IDENTITY = { userId: "7", workspaceId: "9" };

afterEach(() => {
  Sentry.getIsolationScope().setUser(null);
  Sentry.getIsolationScope().setTags({ workspace_id: undefined });
  Sentry.getIsolationScope().setAttributes({
    "user.id": undefined,
    workspace_id: undefined,
  });
});

describe("tagRequestWithIdentity", () => {
  it("names the user by id, and the workspace as a tag", () => {
    tagRequestWithIdentity(IDENTITY);

    const scope = Sentry.getIsolationScope().getScopeData();
    expect(scope.user).toEqual({ id: "7" });
    expect(scope.tags).toEqual({ workspace_id: "9" });
  });

  it("puts the same two on the log lines, which carry attributes", () => {
    tagRequestWithIdentity(IDENTITY);

    const scope = Sentry.getIsolationScope().getScopeData();
    expect(scope.attributes).toMatchObject({
      "user.id": "7",
      workspace_id: "9",
    });
  });
});

describe("tagBrowserWithIdentity", () => {
  it("names the user by id, and the workspace as a tag", () => {
    tagBrowserWithIdentity(IDENTITY);

    const scope = Sentry.getIsolationScope().getScopeData();
    expect(scope.user).toEqual({ id: "7" });
    expect(scope.tags).toEqual({ workspace_id: "9" });
  });

  it("is undone by clearing it, for a logout that does not reload", () => {
    tagBrowserWithIdentity(IDENTITY);

    clearBrowserIdentity();

    const scope = Sentry.getIsolationScope().getScopeData();
    expect(scope.user).toEqual({});
    expect(scope.tags.workspace_id).toBeUndefined();
  });
});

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
