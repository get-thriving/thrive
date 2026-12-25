import {
  AppDistribution,
  AppDistributionState,
  AppPlatform,
  AppShell,
} from "@jupiter/webapi-client";
import { act, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import { GlobalPropertiesContext } from "#/core/config-client";
import { ReleaseUpdateWidget } from "#/core/infra/component/release-update-widget";
import type { FrontDoorInfo } from "#/core/frontdoor";
import { FrontDoorInfoContext } from "#/core/infra/frontdoor-info-context";
import type { ReleaseManifestResult } from "#/core/infra/release";
import { Providers } from "#/core/testing/render";

const BROWSER: FrontDoorInfo = {
  clientVersion: "1.0.0",
  appShell: AppShell.BROWSER,
  appPlatform: AppPlatform.DESKTOP_MACOS,
  appDistribution: AppDistribution.WEB,
  initialWindowWidth: undefined,
};

function manifest(
  latestServerVersion: string,
  ready: AppDistribution[] = [],
): ReleaseManifestResult {
  return {
    ok: true,
    res: {
      latestServerVersion,
      manifest: Object.fromEntries(
        Object.values(AppDistribution).map((it) => [
          it,
          ready.includes(it)
            ? AppDistributionState.READY
            : AppDistributionState.NOT_AVAILABLE,
        ]),
      ) as NonNullable<ReleaseManifestResult["res"]>["manifest"],
    },
  };
}

async function show(
  answer: ReleaseManifestResult | Error,
  frontDoor: FrontDoorInfo = BROWSER,
) {
  vi.stubGlobal(
    "fetch",
    vi.fn(async () => {
      if (answer instanceof Error) {
        throw answer;
      }
      return { json: async () => answer } as Response;
    }),
  );
  render(
    <Providers>
      <GlobalPropertiesContext.Provider
        value={
          { version: "1.0.0" } as React.ContextType<
            typeof GlobalPropertiesContext
          >
        }
      >
        <FrontDoorInfoContext.Provider value={frontDoor}>
          <ReleaseUpdateWidget />
          <p>page</p>
        </FrontDoorInfoContext.Provider>
      </GlobalPropertiesContext.Provider>
    </Providers>,
  );
  // It looks as soon as it is up.
  await act(async () => {
    await vi.advanceTimersByTimeAsync(0);
  });
}

describe("ReleaseUpdateWidget", () => {
  beforeEach(() => {
    vi.useFakeTimers();
  });

  afterEach(() => {
    vi.useRealTimers();
    vi.unstubAllGlobals();
  });

  it("offers to reload into a new version of the web app, and can be dismissed", async () => {
    const reload = vi.fn();
    vi.spyOn(window, "location", "get").mockReturnValue({
      ...window.location,
      reload,
    });
    await show(manifest("1.1.0"));

    expect(
      screen.getByText(
        "There is an update available. Press update to trigger it!",
      ),
    ).toBeTruthy();
    screen.getByRole("button", { name: "Update" }).click();
    expect(reload).toHaveBeenCalledOnce();

    act(() => screen.getByRole("button", { name: "Dismiss" }).click());
    expect(screen.queryByText(/update available/u)).toBeNull();
  });

  it("offers to download a new app where its store has it", async () => {
    await show(manifest("1.1.0", [AppDistribution.MAC_WEB]), {
      ...BROWSER,
      appShell: AppShell.DESKTOP_ELECTRON,
      appDistribution: AppDistribution.MAC_WEB,
    });

    expect(
      screen.getByRole("link", { name: "Download" }).getAttribute("href"),
    ).toBe(`/apps-latest-versions?distribution=${AppDistribution.MAC_WEB}`);
  });

  it("offers the new app on a phone from its own store", async () => {
    await show(manifest("1.1.0", [AppDistribution.GOOGLE_PLAY_STORE]), {
      ...BROWSER,
      appShell: AppShell.MOBILE_CAPACITOR,
      appPlatform: AppPlatform.MOBILE_ANDROID,
      appDistribution: AppDistribution.GOOGLE_PLAY_STORE,
    });

    expect(screen.getByRole("link", { name: "Download" })).toBeTruthy();
  });

  it("reloads instead where the app is not out in its store yet", async () => {
    await show(manifest("1.1.0", [AppDistribution.GOOGLE_PLAY_STORE]), {
      ...BROWSER,
      appShell: AppShell.MOBILE_CAPACITOR,
      appPlatform: AppPlatform.MOBILE_IOS,
      appDistribution: AppDistribution.APP_STORE,
    });

    expect(screen.queryByRole("link", { name: "Download" })).toBeNull();
    expect(screen.getByRole("button", { name: "Update" })).toBeTruthy();
  });

  it("says nothing when up to date, or when it could not look", async () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    await show(manifest("1.0.0"));
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("says nothing when the manifest could not be had", async () => {
    vi.spyOn(console, "error").mockImplementation(() => {});
    await show(new Error("offline"));
    expect(screen.queryByRole("button")).toBeNull();
    expect(console.error).toHaveBeenCalled();
  });

  it("looks again every five minutes", async () => {
    await show(manifest("1.0.0"));
    expect(fetch).toHaveBeenCalledTimes(1);

    await act(async () => {
      await vi.advanceTimersByTimeAsync(5 * 60 * 1000);
    });

    expect(fetch).toHaveBeenCalledTimes(2);
  });

  it("says nothing for a manifest that failed", async () => {
    await show({ ok: false });
    expect(screen.getByText("page")).toBeTruthy();
    expect(screen.queryByRole("button")).toBeNull();
  });
});
