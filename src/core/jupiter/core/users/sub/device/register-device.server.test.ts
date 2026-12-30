// @vitest-environment node
import {
  type ApiClient,
  AppDistribution,
  AppPlatform,
  AppShell,
  type Timezone,
} from "@jupiter/webapi-client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type { FrontDoorInfo } from "#/core/frontdoor";
import { saveFrontDoorInfo } from "#/core/frontdoor.server";
import { makeFakeApiClient } from "#/core/testing/fake-api-client";
import {
  type DeviceCookie,
  loadDeviceCookie,
  saveDeviceCookie,
} from "#/core/users/sub/device/device-cookie.server";
import {
  currentDeviceId,
  registerDevice,
} from "#/core/users/sub/device/register-device.server";
import { aUser } from "#/core/users/testing/user";

vi.mock("#/core/config-server", () => ({
  GLOBAL_PROPERTIES: { version: "9.9.9" },
}));

const FIREFOX_ON_LINUX =
  "Mozilla/5.0 (X11; Linux x86_64; rv:133.0) Gecko/20100101 Firefox/133.0";
const USER = aUser({ timezone: "Australia/Sydney" as Timezone });
const APP_ID = "a".repeat(64);
const IPHONE_APP: FrontDoorInfo = {
  clientVersion: "1.2.3",
  appShell: AppShell.MOBILE_CAPACITOR,
  appPlatform: AppPlatform.MOBILE_IOS,
  appDistribution: AppDistribution.APP_STORE,
  deviceId: APP_ID,
};

async function requestFrom(device: {
  cookie?: DeviceCookie;
  frontDoor?: FrontDoorInfo;
}) {
  const cookies = [];
  if (device.cookie) {
    cookies.push(await saveDeviceCookie(device.cookie, true));
  }
  if (device.frontDoor) {
    cookies.push(await saveFrontDoorInfo(device.frontDoor));
  }
  return new Request("https://app.example.com/app/workspace", {
    headers: {
      Cookie: cookies.map((c) => c.split(";")[0]).join("; "),
      "User-Agent": FIREFOX_ON_LINUX,
    },
  });
}

async function readBack(setCookie: string) {
  return await loadDeviceCookie(
    new Request("https://app.example.com/app", {
      headers: { Cookie: setCookie.split(";")[0] },
    }),
  );
}

describe("registering a device", () => {
  const apiClient = makeFakeApiClient();
  const register = (request: Request, user = USER) =>
    registerDevice(request, apiClient as unknown as ApiClient, user, true);

  beforeEach(() => {
    vi.useFakeTimers({
      toFake: ["Date"],
      now: new Date("2026-06-05T10:00:00Z"),
    });
    apiClient.users.deviceRegister.mockReset().mockResolvedValue({} as never);
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("tells of a browser what it is, by the id we gave it", async () => {
    const setCookie = await register(
      await requestFrom({ cookie: { id: "id-1" } }),
    );

    expect(apiClient.users.deviceRegister).toHaveBeenCalledWith({
      device_id: "id-1",
      previous_device_id: undefined,
      default_name: "Firefox on Linux",
      app_shell: AppShell.BROWSER,
      app_platform: AppPlatform.DESKTOP_LINUX,
      app_distribution: AppDistribution.WEB,
      app_version: "9.9.9",
    });
    expect((await readBack(setCookie!)).id).toBe("id-1");
  });

  it("tells of an app what the app says, and the id it had before", async () => {
    await register(
      await requestFrom({ cookie: { id: "id-1" }, frontDoor: IPHONE_APP }),
    );

    expect(apiClient.users.deviceRegister).toHaveBeenCalledWith({
      device_id: APP_ID,
      previous_device_id: "id-1",
      default_name: "Thrive on iPhone",
      app_shell: AppShell.MOBILE_CAPACITOR,
      app_platform: AppPlatform.MOBILE_IOS,
      app_distribution: AppDistribution.APP_STORE,
      app_version: "1.2.3",
    });
  });

  it("goes by the browser an installed web app runs in now", async () => {
    await register(
      await requestFrom({
        cookie: { id: "id-1" },
        frontDoor: {
          clientVersion: "0.0.1",
          appShell: AppShell.PWA,
          appPlatform: AppPlatform.DESKTOP_MACOS,
          appDistribution: AppDistribution.MAC_WEB,
        },
      }),
    );

    expect(apiClient.users.deviceRegister).toHaveBeenCalledWith(
      expect.objectContaining({
        default_name: "Thrive web app on Linux",
        app_platform: AppPlatform.DESKTOP_LINUX,
        app_distribution: AppDistribution.WEB,
        app_version: "9.9.9",
      }),
    );
  });

  it("happens once a day, the user's, and again for another user", async () => {
    const cookie = await readBack(
      (await register(await requestFrom({ cookie: { id: "id-1" } })))!,
    );
    const again = async (user = USER) =>
      await register(await requestFrom({ cookie }), user);

    expect(await again()).toBeNull();
    expect(apiClient.users.deviceRegister).toHaveBeenCalledTimes(1);

    expect(await again({ ...USER, ref_id: "2" })).not.toBeNull();

    // Still the 5th in UTC, and the 6th in Sydney.
    vi.setSystemTime(new Date("2026-06-05T14:30:00Z"));
    expect(await again()).not.toBeNull();
    expect(apiClient.users.deviceRegister).toHaveBeenCalledTimes(3);
  });

  it("keeps what else the device's cookie says", async () => {
    const setCookie = await register(
      await requestFrom({ cookie: { id: "id-1", pushed: "mark" } }),
    );

    expect((await readBack(setCookie!)).pushed).toBe("mark");
  });

  it("waits for a browser that has no id yet", async () => {
    expect(await register(await requestFrom({}))).toBeNull();
    expect(apiClient.users.deviceRegister).not.toHaveBeenCalled();
  });

  it("never fails the page, and tries again the next time", async () => {
    const logged = vi
      .spyOn(console, "error")
      .mockImplementation(() => undefined);
    apiClient.users.deviceRegister.mockRejectedValue(new Error("down"));

    expect(
      await register(await requestFrom({ cookie: { id: "id-1" } })),
    ).toBeNull();
    expect(logged).toHaveBeenCalled();
    logged.mockRestore();
  });
});

describe("currentDeviceId", () => {
  it("is the id the device of a request goes by", async () => {
    expect(await currentDeviceId(await requestFrom({}))).toBeUndefined();
    expect(
      await currentDeviceId(await requestFrom({ cookie: { id: "id-1" } })),
    ).toBe("id-1");
    expect(
      await currentDeviceId(
        await requestFrom({ cookie: { id: "id-1" }, frontDoor: IPHONE_APP }),
      ),
    ).toBe(APP_ID);
  });
});
