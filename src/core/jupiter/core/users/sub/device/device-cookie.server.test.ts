// @vitest-environment node
import { AppDistribution, AppPlatform, AppShell } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import type { FrontDoorInfo } from "#/core/frontdoor";
import {
  deviceIdFor,
  ensureDeviceCookie,
  loadDeviceCookie,
  saveDeviceCookie,
} from "#/core/users/sub/device/device-cookie.server";

const BROWSER: FrontDoorInfo = {
  clientVersion: "1.2.3",
  appShell: AppShell.BROWSER,
  appPlatform: AppPlatform.DESKTOP_MACOS,
  appDistribution: AppDistribution.WEB,
};
const APP_ID = "a".repeat(64);

function requestWith(cookie?: string) {
  const headers = new Headers();
  if (cookie) {
    headers.set("Cookie", cookie.split(";")[0]);
  }
  return new Request("https://app.example.com/app", { headers });
}

describe("the device cookie", () => {
  it("gives back what was saved", async () => {
    const saved = { id: "id-1", registered: "yes" };

    const cookie = await saveDeviceCookie(saved, true);

    expect(await loadDeviceCookie(requestWith(cookie))).toEqual(saved);
  });

  it("is out of the reach of scripts, and lasts a year", async () => {
    const cookie = await saveDeviceCookie({ id: "id-1" }, true);

    expect(cookie).toContain("HttpOnly");
    expect(cookie).toContain("Secure");
    expect(cookie).toContain("SameSite=Lax");
    expect(cookie).toContain("Max-Age=31536000");
    expect(cookie).not.toContain("Domain");
    expect(await saveDeviceCookie({ id: "id-1" }, false)).not.toContain(
      "Secure",
    );
  });

  it("is empty when there is none, or one we can't read", async () => {
    expect(await loadDeviceCookie(requestWith())).toEqual({});
    expect(
      await loadDeviceCookie(requestWith("_jupiter_device=garbage")),
    ).toEqual({});
  });
});

describe("the id a device goes by", () => {
  it("is its own if the app sent one, and the cookie's otherwise", () => {
    expect(deviceIdFor(BROWSER, {})).toBeUndefined();
    expect(deviceIdFor(BROWSER, { id: "id-1" })).toBe("id-1");
    expect(deviceIdFor({ ...BROWSER, deviceId: APP_ID }, { id: "id-1" })).toBe(
      APP_ID,
    );
  });
});

describe("ensureDeviceCookie", () => {
  it("gives a random id to a browser that has none, once", async () => {
    const cookie = await ensureDeviceCookie(requestWith(), BROWSER, true);
    const other = await ensureDeviceCookie(requestWith(), BROWSER, true);

    const { id } = await loadDeviceCookie(requestWith(cookie!));
    expect(id).toMatch(/^[0-9a-f-]{36}$/);
    expect(await loadDeviceCookie(requestWith(other!))).not.toEqual({ id });
    expect(
      await ensureDeviceCookie(requestWith(cookie!), BROWSER, true),
    ).toBeNull();
  });

  it("leaves alone an app that has an id of its own", async () => {
    expect(
      await ensureDeviceCookie(
        requestWith(),
        { ...BROWSER, deviceId: APP_ID },
        true,
      ),
    ).toBeNull();
  });
});
