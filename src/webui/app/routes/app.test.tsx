import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { loadFrontDoorInfo } from "@jupiter/core/frontdoor.server";
import {
  tagRequestWithAppShell,
  tagBrowserWithAppShell,
} from "@jupiter/core/infra/telemetry/sentry/sentry-tags";
import { ShellFeature } from "@jupiter/core/frontdoor";
import { ensureDeviceCookie } from "@jupiter/core/users/sub/device/device-cookie.server";
import { AppDistribution, AppPlatform, AppShell } from "@jupiter/webapi-client";

import * as page from "~/routes/app";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

vi.mock("@jupiter/core/config-server", () => ({
  GLOBAL_PROPERTIES: { version: "1.2.3" },
}));
vi.mock("@jupiter/core/config-client", async (importOriginal) => ({
  ...(await importOriginal<object>()),
  serverToClientGlobalProperties: vi.fn((props: object) => ({ client: props })),
}));
vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: {
    webUiUrl: "https://app.example.com",
    sessionCookieSecure: true,
  },
  serverToClientServiceProperties: vi.fn(
    (props: object, frontDoor: object) => ({
      client: props,
      frontDoor,
    }),
  ),
}));
vi.mock("@jupiter/core/users/sub/device/device-cookie.server", () => ({
  ensureDeviceCookie: vi.fn(async () => null),
}));
vi.mock("@jupiter/core/frontdoor.server", () => ({
  loadFrontDoorInfo: vi.fn(async () => ({ appShell: "browser" })),
}));
vi.mock(
  "@jupiter/core/infra/telemetry/sentry/sentry-tags",
  async (importOriginal) => ({
    ...(await importOriginal<object>()),
    tagRequestWithAppShell: vi.fn(),
    tagBrowserWithAppShell: vi.fn(),
  }),
);

const capacitor = vi.hoisted(() => ({
  remove: vi.fn(),
  backButton: undefined as undefined | (() => void),
  addListener: vi.fn(),
  exitApp: vi.fn(),
  openInBrowser: vi.fn(),
  hideSplash: vi.fn(),
}));
vi.mock("@capacitor/app", () => ({
  App: {
    addListener: capacitor.addListener,
    exitApp: capacitor.exitApp,
  },
}));
vi.mock("@capacitor/browser", () => ({
  Browser: { open: capacitor.openInBrowser },
}));
vi.mock("@capacitor/splash-screen", () => ({
  SplashScreen: { hide: capacitor.hideSplash },
}));

describe("the app", () => {
  it("hands the client the properties it may see, for the shell it runs in", async () => {
    const args = loaderArgs("/app");
    args.request.headers.set("Cookie", "frontdoor=x");
    args.request.headers.set("User-Agent", "Firefox");

    const loaded = await page.loader(args);

    expect(loaded.init).toBeNull();
    expect(loaded.data).toEqual({
      globalProperties: { client: { version: "1.2.3" } },
      serviceProperties: {
        client: expect.objectContaining({
          webUiUrl: "https://app.example.com",
        }),
        frontDoor: { appShell: "browser" },
      },
    });
    expect(loadFrontDoorInfo).toHaveBeenCalledWith(
      "1.2.3",
      "frontdoor=x",
      "Firefox",
    );
    expect(tagRequestWithAppShell).toHaveBeenCalledWith({
      appShell: "browser",
    });
  });

  it("gives a browser it does not know an id to go by", async () => {
    vi.mocked(ensureDeviceCookie).mockResolvedValueOnce("device=1");
    const args = loaderArgs("/app");

    const loaded = await page.loader(args);

    expect(loaded.init?.headers).toEqual({ "Set-Cookie": "device=1" });
    expect(ensureDeviceCookie).toHaveBeenCalledWith(
      args.request,
      { appShell: "browser" },
      true,
    );
  });

  it("never loads again", () => {
    expect(page.shouldRevalidate({} as never)).toBe(false);
  });
});

describe("the app, shown", () => {
  const BROWSER = {
    clientVersion: "1.0.0",
    appShell: AppShell.BROWSER,
    appPlatform: AppPlatform.DESKTOP_MACOS,
    appDistribution: AppDistribution.WEB,
  };

  beforeEach(() => {
    capacitor.addListener.mockImplementation(
      async (_event: string, handler: () => void) => {
        capacitor.backButton = handler;
        return { remove: capacitor.remove };
      },
    );
  });

  function show(frontDoorInfo: object = BROWSER) {
    return renderRoute(page, {
      path: "/app",
      loaderData: {
        globalProperties: { version: "1.2.3" },
        serviceProperties: { frontDoorInfo },
      },
      children: [
        {
          index: true,
          Component: () => (
            <>
              <p>The page</p>
              <a href="https://example.com/away">Away</a>
              <a href="/app/workspace">Home</a>
            </>
          ),
        },
      ],
    });
  }

  it("shows the page under it, in a browser, and tags the browser with its shell", async () => {
    show();

    expect(await screen.findByText("The page")).toBeTruthy();
    expect(tagBrowserWithAppShell).toHaveBeenCalledWith(BROWSER);
    expect(capacitor.hideSplash).not.toHaveBeenCalled();
    expect(capacitor.addListener).not.toHaveBeenCalled();
  });

  it("hides the splash screen in the mobile app", async () => {
    show({ ...BROWSER, appShell: AppShell.MOBILE_CAPACITOR });

    await screen.findByText("The page");
    expect(capacitor.hideSplash).toHaveBeenCalled();
  });

  it.each([AppPlatform.MOBILE_ANDROID, AppPlatform.TABLET_ANDROID])(
    "on %s, the back button leaves the app from its first page, and stops listening once gone",
    async (appPlatform) => {
      const { unmount } = show({ ...BROWSER, appPlatform });

      await screen.findByText("The page");
      await expect.poll(() => capacitor.backButton).toBeDefined();
      capacitor.backButton!();
      expect(capacitor.exitApp).toHaveBeenCalled();

      unmount();
      await expect.poll(() => capacitor.remove.mock.calls.length).toBe(1);
    },
  );

  it("on Android, the back button goes back once there is somewhere to go", async () => {
    const { user } = show({
      ...BROWSER,
      appPlatform: AppPlatform.MOBILE_ANDROID,
    });

    await user.click(await screen.findByRole("link", { name: "Home" }));
    await expect.poll(() => capacitor.backButton).toBeDefined();
    window.history.replaceState({ idx: 1 }, "");
    capacitor.backButton!();

    expect(capacitor.exitApp).not.toHaveBeenCalled();
  });

  it("opens a link to another site in the system browser, where the shell can", async () => {
    const { user } = show({
      ...BROWSER,
      appShell: AppShell.MOBILE_CAPACITOR,
      shellFeatures: [ShellFeature.EXTERNAL_BROWSER],
    });

    await user.click(await screen.findByRole("link", { name: "Away" }));
    await user.click(screen.getByRole("link", { name: "Home" }));

    expect(capacitor.openInBrowser.mock.calls).toEqual([
      [{ url: "https://example.com/away" }],
    ]);
  });

  it("leaves links alone where the shell cannot open the system browser", async () => {
    const { user } = show({ ...BROWSER, appShell: AppShell.MOBILE_CAPACITOR });

    await user.click(await screen.findByRole("link", { name: "Away" }));

    expect(capacitor.openInBrowser).not.toHaveBeenCalled();
  });
});
