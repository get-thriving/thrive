// @vitest-environment node
import { AppDistribution, AppPlatform, AppShell } from "@jupiter/webapi-client";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { loadFrontDoorInfo } from "#/core/frontdoor.server";
import { FRONTDOOR_HEADER, TRACE_ID_HEADER } from "#/core/infra/names";

vi.mock("#/core/config-server", () => ({
  GLOBAL_PROPERTIES: { version: "1.2.3" },
}));
vi.mock("#/core/frontdoor.server", () => ({ loadFrontDoorInfo: vi.fn() }));

const FRONT_DOOR = {
  clientVersion: "1.2.3",
  appShell: AppShell.BROWSER,
  appPlatform: AppPlatform.DESKTOP_MACOS,
  appDistribution: AppDistribution.WEB,
};

function request(token?: string): Request {
  return new Request("http://x/app", {
    headers: {
      Cookie: "frontdoor=1",
      "User-Agent": "Ada's browser",
      ...(token ? { Authorization: token } : {}),
    },
  });
}

async function fresh() {
  vi.resetModules();
  return await import("#/core/infra/api-clients.server");
}

describe("api clients", () => {
  beforeEach(() => {
    vi.mocked(loadFrontDoorInfo).mockReset();
    vi.mocked(loadFrontDoorInfo).mockResolvedValue(FRONT_DOOR);
  });

  it("needs the service to say where the WebAPI is first", async () => {
    const clients = await fresh();

    await expect(clients.getGuestApiClient(request())).rejects.toThrow(
      "registerApiClients",
    );
  });

  it("makes a client per token, telling the WebAPI the front door", async () => {
    const clients = await fresh();
    clients.registerApiClients({
      webApiServerUrl: "http://webapi",
      readsFrontDoorCookie: true,
      getAuthToken: async (req) =>
        req.headers.get("Authorization") ?? undefined,
    });

    const ada = await clients.getLoggedInApiClient(request("ada"));
    const again = await clients.getGuestApiClient(request("ada"));
    const guest = await clients.getGuestApiClient(request());

    expect(again).toBe(ada);
    expect(guest).not.toBe(ada);
    expect(ada.request.config.BASE).toBe("http://webapi");
    expect(ada.request.config.TOKEN).toBe("ada");
    const headers = ada.request.config.HEADERS as Record<string, string>;
    expect(headers[FRONTDOOR_HEADER]).toBe("1.2.3:browser:desktop-macos:web");
    expect(headers[TRACE_ID_HEADER]).toBeTruthy();
    expect(loadFrontDoorInfo).toHaveBeenCalledWith(
      "1.2.3",
      "frontdoor=1",
      "Ada's browser",
    );
  });

  it("sends a guest to the login page when a login is needed", async () => {
    const clients = await fresh();
    clients.registerApiClients({
      webApiServerUrl: "http://webapi",
      readsFrontDoorCookie: true,
      getAuthToken: async () => undefined,
      loginPath: "/login",
    });

    const thrown = await clients
      .getLoggedInApiClient(request())
      .catch((error: Response) => error);

    expect((thrown as Response).headers.get("Location")).toBe("/login");
  });

  it("serves the published site with no sessions and no front door cookie", async () => {
    const clients = await fresh();
    clients.registerApiClients({
      webApiServerUrl: "http://webapi",
      readsFrontDoorCookie: false,
    });

    const guest = await clients.getGuestApiClient(request());

    expect(guest.request.config.TOKEN).toBeUndefined();
    expect(loadFrontDoorInfo).toHaveBeenCalledWith(
      "1.2.3",
      null,
      "Ada's browser",
    );
    const thrown = await clients
      .getLoggedInApiClient(request())
      .catch((error: Response) => error);
    expect((thrown as Response).headers.get("Location")).toBe("/");
  });

  it("takes a front door it is given over the request's", async () => {
    const clients = await fresh();
    clients.registerApiClients({
      webApiServerUrl: "http://webapi",
      readsFrontDoorCookie: true,
    });

    await clients.getGuestApiClient(request(), FRONT_DOOR);

    expect(loadFrontDoorInfo).not.toHaveBeenCalled();
  });
});
