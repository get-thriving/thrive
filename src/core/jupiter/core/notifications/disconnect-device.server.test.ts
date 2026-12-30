// @vitest-environment node
import type { ApiClient } from "@jupiter/webapi-client";
import { describe, expect, it, vi } from "vitest";

import { disconnectDevice } from "#/core/notifications/disconnect-device.server";
import { apiClient } from "#/core/testing/fake-api-client";
import {
  type DeviceCookie,
  loadDeviceCookie,
  saveDeviceCookie,
} from "#/core/users/sub/device/device-cookie.server";

vi.mock("#/core/config-server", () => ({
  GLOBAL_PROPERTIES: { version: "9.9.9" },
}));

const NOTIFIED = { id: "id-1", registered: "today", pushed: "mark" };

function requestWith(setCookie: string) {
  return new Request("https://app.example.com/app/lifecycle/logout", {
    headers: { Cookie: setCookie.split(";")[0] },
  });
}

async function disconnect(
  cookie: DeviceCookie,
  getApiClient = async () => apiClient as unknown as ApiClient,
) {
  const setCookie = await disconnectDevice(
    requestWith(await saveDeviceCookie(cookie, true)),
    getApiClient,
    true,
  );
  return setCookie && (await loadDeviceCookie(requestWith(setCookie)));
}

describe("disconnectDevice", () => {
  it("stops the nudges to the device, and forgets it told of an address", async () => {
    apiClient.application.notificationsDisconnect.mockResolvedValue(
      null as never,
    );

    expect(await disconnect(NOTIFIED)).toEqual({
      id: "id-1",
      registered: "today",
    });
    expect(apiClient.application.notificationsDisconnect).toHaveBeenCalledWith({
      device_id: "id-1",
    });
  });

  it.each([
    ["was getting none", { id: "id-1" }],
    ["has no id", { pushed: "mark" }],
  ])("asks for nothing for a device that %s", async (_what, cookie) => {
    expect(await disconnect(cookie)).toBeNull();
    expect(
      apiClient.application.notificationsDisconnect,
    ).not.toHaveBeenCalled();
  });

  it("logs a failure and goes on, so they can always sign out", async () => {
    const logged = vi.spyOn(console, "error").mockImplementation(() => {});
    apiClient.application.notificationsDisconnect.mockRejectedValue(
      new Error("down"),
    );

    expect(await disconnect(NOTIFIED)).not.toHaveProperty("pushed");
    expect(logged).toHaveBeenCalled();
  });

  it("has nothing to say of a session that is over", async () => {
    const logged = vi.spyOn(console, "error").mockImplementation(() => {});

    expect(
      await disconnect(NOTIFIED, async () => {
        throw new Response(null, { status: 302 });
      }),
    ).not.toHaveProperty("pushed");
    expect(logged).not.toHaveBeenCalled();
  });
});
