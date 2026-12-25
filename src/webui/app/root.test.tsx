// @vitest-environment node
import { ColorScheme } from "@jupiter/webapi-client";
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { refuseCrossSiteActions } from "@jupiter/core/infra/refuse-cross-site-actions";
import { carrySectionFiltersThroughRedirects } from "@jupiter/core/infra/carry-section-filters-through-redirects";

import { links, loader, meta, middleware, shouldRevalidate } from "~/root";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);
vi.mock("@jupiter/core/config-server", () => ({
  GLOBAL_PROPERTIES: {
    publicName: "Thrive",
    hosting: "hosted-global",
    env: "production",
    version: "1.2.3",
    telemetry: "sentry",
    sentryDsn: "https://key@sentry.example.org/1",
  },
}));

function load(path: string, cookie?: string) {
  const args = loaderArgs(path);
  if (cookie) {
    args.request.headers.set("Cookie", cookie);
  }
  return loader(args);
}

describe("the root of the WebUI", () => {
  it("draws a page outside the workspace in the default look, asking no one", async () => {
    const result = await load("/app/lifecycle/login/local/login");

    expect(apiClient.users.webUiSettingsLoad).not.toHaveBeenCalled();
    expect(result).toMatchObject({
      colorScheme: ColorScheme.SYSTEM,
      useExpandedRail: false,
      keyBindings: undefined,
      osColorScheme: null,
    });
    expect(result.sentry).toMatchObject({ service: "webui" });
  });

  it("draws the workspace as its user set it up", async () => {
    apiClient.users.webUiSettingsLoad.mockResolvedValue({
      web_ui_settings: {
        color_scheme: ColorScheme.DARK,
        use_expanded_rail: true,
        key_bindings: { search: "mod+k" },
      },
    } as never);

    expect(await load("/app/workspace/calendar")).toMatchObject({
      colorScheme: ColorScheme.DARK,
      useExpandedRail: true,
      keyBindings: { search: "mod+k" },
    });
  });

  it("draws the workspace in the default look when the settings could not be loaded", async () => {
    apiClient.users.webUiSettingsLoad.mockRejectedValue(makeApiError(401));

    expect(
      await load("/app/workspace", "_jupiter_os_color_scheme=light"),
    ).toMatchObject({
      colorScheme: ColorScheme.SYSTEM,
      useExpandedRail: false,
      osColorScheme: "light",
    });
  });

  it("is titled by the public name", async () => {
    const loaderData = await load("/app");

    expect(meta({ loaderData })).toEqual([{ title: "Thrive" }]);
  });

  it("loads the fonts and names the app's manifest", () => {
    expect(links()).toHaveLength(9);
    expect(links()).toContainEqual({ rel: "manifest", href: "/pwa-manifest" });
  });

  it("refuses other sites' posts, then carries the section filters through redirects", () => {
    expect(middleware).toEqual([
      refuseCrossSiteActions,
      carrySectionFiltersThroughRedirects,
    ]);
  });

  describe("is loaded again", () => {
    const between = (current: string, next: string) =>
      shouldRevalidate({
        currentUrl: new URL(current, "http://localhost"),
        nextUrl: new URL(next, "http://localhost"),
      } as never);

    it("when asked to", () => {
      expect(
        between("/app/workspace/a", "/app/workspace/b?invalidateTopLevel=1"),
      ).toBe(true);
    });

    it("on going into the workspace or out of it", () => {
      expect(between("/app/lifecycle/login", "/app/workspace")).toBe(true);
      expect(between("/app/workspace/x", "/app/lifecycle/logout")).toBe(true);
    });

    it("but not within the workspace or outside it", () => {
      expect(between("/app/workspace/a", "/app/workspace/b")).toBe(false);
      expect(between("/app/lifecycle/a", "/app/lifecycle/b")).toBe(false);
    });
  });
});
