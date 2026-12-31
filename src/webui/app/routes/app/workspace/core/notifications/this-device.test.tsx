// @vitest-environment node
import { beforeEach, describe, expect, it, vi } from "vitest";
import { PushChannel } from "@jupiter/webapi-client";
import { loadNotifications } from "@jupiter/core/notifications/load-notifications.server";
import {
  aNotificationSettings,
  aNotifiedDevice,
} from "@jupiter/core/notifications/testing/notifications";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import {
  loadDeviceCookie,
  saveDeviceCookie,
} from "@jupiter/core/users/sub/device/device-cookie.server";
import { currentDeviceId } from "@jupiter/core/users/sub/device/register-device.server";
import { aDevice } from "@jupiter/core/users/sub/device/testing/device";

import * as page from "~/routes/app/workspace/core/notifications/this-device";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

vi.mock("@jupiter/core/notifications/load-notifications.server", () => ({
  loadNotifications: vi.fn(async () => null),
}));

vi.mock("@jupiter/core/users/sub/device/register-device.server", () => ({
  currentDeviceId: vi.fn(async () => undefined),
}));

vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: { sessionCookieSecure: true },
}));

const PATH = "/app/workspace/core/notifications/this-device";
const ID = aDevice().device_id;

beforeEach(() => {
  vi.mocked(currentDeviceId).mockResolvedValue(ID);
});

describe("whether to offer notifications", () => {
  function theyAreSent(
    devices = [aNotifiedDevice({ device_ref_id: "2" })],
    settings = aNotificationSettings(),
  ) {
    vi.mocked(loadNotifications).mockResolvedValue({
      notification_settings: settings,
      devices,
      channels: [PushChannel.WEB_PUSH],
      web_push_public_key: "key",
    });
    apiClient.users.deviceFind.mockResolvedValue({ devices: [aDevice()] });
  }

  it("is yes for a device that never had them", async () => {
    theyAreSent();

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      offering: { channels: [PushChannel.WEB_PUSH], publicKey: "key" },
      canBeOffered: true,
    });
  });

  it.each([
    [true, true],
    [false, false],
  ])(
    "goes by whether they want any at all, as %s for one kind",
    async (wants_streak_last_call, canBeOffered) => {
      theyAreSent(
        undefined,
        aNotificationSettings({
          wants_habits_of_the_day: false,
          wants_streak_last_call,
        }),
      );

      expect(await page.loader(loaderArgs(PATH))).toMatchObject({
        canBeOffered,
      });
    },
  );

  it("is no for one that had them before", async () => {
    theyAreSent([aNotifiedDevice({ is_connected: false })]);

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      canBeOffered: false,
    });
  });

  it("is no for one we don't know yet", async () => {
    theyAreSent();
    vi.mocked(currentDeviceId).mockResolvedValue("other");

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      canBeOffered: false,
    });
  });

  it("is no where none are sent", async () => {
    apiClient.users.deviceFind.mockResolvedValue({ devices: [aDevice()] });

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      offering: null,
      canBeOffered: false,
    });
  });

  it("is no when we can't tell, and the page goes on", async () => {
    const logged = vi.spyOn(console, "error").mockImplementation(() => {});
    apiClient.users.deviceFind.mockRejectedValue(new Error("down"));

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      canBeOffered: false,
    });
    expect(logged).toHaveBeenCalled();
  });
});

describe("saying where the device gets its pushes", () => {
  async function post(intent: string) {
    const args = actionArgs(PATH, {
      intent,
      pushAddress: "web-push {}",
      mark: "new mark",
    });
    args.request.headers.set(
      "Cookie",
      (await saveDeviceCookie({ id: ID, pushed: "old" }, true)).split(";")[0],
    );
    return await page.action(args);
  }

  it.each([
    ["turn-on", "notificationsTurnOn"],
    ["reconnect", "notificationsReconnect"],
  ] as const)("does %s, and keeps the mark", async (intent, method) => {
    apiClient.application[method].mockResolvedValue(null as never);

    const result = (await post(intent)) as {
      data: unknown;
      init: { headers: Record<string, string> };
    };

    expect(apiClient.application[method]).toHaveBeenCalledWith({
      device_id: ID,
      push_address: "web-push {}",
    });
    expect(result.data).toEqual({ theType: "no-error-no-data" });
    const cookie = await loadDeviceCookie(
      new Request("https://app.example.com/", {
        headers: { Cookie: result.init.headers["Set-Cookie"].split(";")[0] },
      }),
    );
    expect(cookie).toEqual({ id: ID, pushed: "new mark" });
  });

  it("needs a device we know", async () => {
    vi.mocked(currentDeviceId).mockResolvedValue(undefined);

    expect(await post("turn-on")).toMatchObject({
      theType: "some-error-no-data",
    });
  });

  it("says why the WebAPI refused to turn them on", async () => {
    apiClient.application.notificationsTurnOn.mockRejectedValue(
      makeApiError(422, validationErrorBody("push_address", "Unknown")),
    );

    expect(await post("turn-on")).toMatchObject({
      theType: "some-error-no-data",
      fieldErrors: { "/push_address": "Unknown" },
    });
  });

  it("only logs a failure to reconnect, as nobody asked for it", async () => {
    const logged = vi.spyOn(console, "error").mockImplementation(() => {});
    apiClient.application.notificationsReconnect.mockRejectedValue(
      makeApiError(500),
    );

    expect(await post("reconnect")).toEqual({ theType: "no-error-no-data" });
    expect(logged).toHaveBeenCalled();
  });
});
