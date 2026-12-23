import { describe, expect, it } from "vitest";

import { gpsFromForm } from "#/core/common/sub/locations/gps-from-form";

describe("the GPS coordinates of a location's form", () => {
  it("are none when both are empty", () => {
    expect(gpsFromForm(undefined, " ")).toEqual({ kind: "gps", gps: null });
  });

  it("are the two numbers", () => {
    expect(gpsFromForm(" 44.43 ", "-26.1")).toEqual({
      kind: "gps",
      gps: { latitude: 44.43, longitude: -26.1 },
    });
  });

  it.each([
    ["44.43", "", "/gps/longitude"],
    ["", "26.1", "/gps/latitude"],
    ["north", "26.1", "/gps/latitude"],
    ["44.43", "Infinity", "/gps/longitude"],
  ])("are an error on the field at fault for %j, %j", (lat, lng, field) => {
    const result = gpsFromForm(lat, lng);

    expect(result.kind).toBe("error");
    if (result.kind === "error") {
      expect(Object.keys(result.error.fieldErrors)).toEqual([field]);
    }
  });
});
