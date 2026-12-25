import { screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { loadFrontDoorInfo } from "@jupiter/core/frontdoor.server";
import { AppShell } from "@jupiter/webapi-client";

import * as page from "~/routes/app/pick-server";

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

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      appShell: "desktop-electron",
    });
  });

  it("sends any other shell on to the workspace", async () => {
    vi.mocked(loadFrontDoorInfo).mockResolvedValue({
      appShell: "browser",
    } as never);

    expect(locationOf(await page.loader(loaderArgs(PATH)))).toBe(
      "/app/workspace",
    );
  });
});

describe("picking a server, shown", () => {
  const where = { href: "", replace: vi.fn() };

  beforeEach(() => {
    where.href = "";
    vi.stubGlobal("location", where);
    vi.stubGlobal("pickServer", { openPicker: vi.fn() });
    vi.stubGlobal("WEBVIEW_SERVER_URL", "capacitor://localhost");
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  function show(appShell: AppShell) {
    renderRoute(page, {
      path: "/app/pick-server",
      loaderData: { appShell },
    });
  }

  it("asks the desktop app to open its picker", async () => {
    show(AppShell.DESKTOP_ELECTRON);

    expect(await screen.findByText("Opening the server picker…")).toBeTruthy();
    // The page asks once it is shown, which can come a moment after.
    await vi.waitFor(() =>
      expect(window.pickServer.openPicker).toHaveBeenCalled(),
    );
  });

  it("opens the mobile app's own picker page", async () => {
    show(AppShell.MOBILE_CAPACITOR);

    await screen.findByText("Opening the server picker…");
    await vi.waitFor(() =>
      expect(where.href).toBe("capacitor://localhost/pick-server.html"),
    );
  });

  it("sends a browser on to the workspace", async () => {
    show(AppShell.BROWSER);

    await screen.findByText("Opening the server picker…");
    await vi.waitFor(() =>
      expect(where.replace).toHaveBeenCalledWith("/app/workspace"),
    );
  });
});
