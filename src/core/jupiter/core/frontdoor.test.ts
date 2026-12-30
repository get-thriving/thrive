import { AppDistribution, AppPlatform, AppShell } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  FRONT_DOOR_INFO_SCHEMA,
  hasShellFeature,
  ShellFeature,
} from "#/core/frontdoor";

const BASE = {
  clientVersion: "1.3.3",
  appShell: AppShell.MOBILE_CAPACITOR,
  appPlatform: AppPlatform.MOBILE_IOS,
  appDistribution: AppDistribution.APP_STORE,
};

describe("FRONT_DOOR_INFO_SCHEMA", () => {
  it("reads shell features from the URL's comma-separated list", () => {
    const info = FRONT_DOOR_INFO_SCHEMA.parse({
      ...BASE,
      shellFeatures: "local-picker,external-browser",
    });
    expect(info.shellFeatures).toEqual(["local-picker", "external-browser"]);
  });

  it("reads shell features back from the cookie's array", () => {
    const info = FRONT_DOOR_INFO_SCHEMA.parse({
      ...BASE,
      shellFeatures: ["local-picker"],
    });
    expect(info.shellFeatures).toEqual(["local-picker"]);
  });

  it("accepts shells that list no features", () => {
    expect(FRONT_DOOR_INFO_SCHEMA.parse(BASE).shellFeatures).toBeUndefined();
    expect(
      FRONT_DOOR_INFO_SCHEMA.parse({ ...BASE, shellFeatures: "" })
        .shellFeatures,
    ).toEqual([]);
  });
});

describe("the id of the device", () => {
  const DEVICE_ID = "a".repeat(64);

  it("is what the shell sent", () => {
    expect(
      FRONT_DOOR_INFO_SCHEMA.parse({ ...BASE, deviceId: DEVICE_ID }).deviceId,
    ).toBe(DEVICE_ID);
  });

  it("is none for a shell that sends none, and for one we can't use", () => {
    expect(FRONT_DOOR_INFO_SCHEMA.parse(BASE).deviceId).toBeUndefined();
    for (const deviceId of ["", "short", "a".repeat(65), "<script>alert(1)"]) {
      const info = FRONT_DOOR_INFO_SCHEMA.parse({ ...BASE, deviceId });
      expect(info.deviceId).toBeUndefined();
      expect(info.clientVersion).toBe("1.3.3");
    }
  });
});

describe("hasShellFeature", () => {
  it("is true only for listed features", () => {
    const info = FRONT_DOOR_INFO_SCHEMA.parse({
      ...BASE,
      shellFeatures: "local-picker,some-future-feature",
    });
    expect(hasShellFeature(info, ShellFeature.LOCAL_PICKER)).toBe(true);
    expect(hasShellFeature(info, ShellFeature.EXTERNAL_BROWSER)).toBe(false);
  });

  it("is false for an older shell that lists nothing", () => {
    const info = FRONT_DOOR_INFO_SCHEMA.parse(BASE);
    expect(hasShellFeature(info, ShellFeature.LOCAL_PICKER)).toBe(false);
  });
});
