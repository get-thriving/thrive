import { ScheduleStreamColor } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  scheduleStreamColorContrastingHex,
  scheduleStreamColorHex,
  scheduleStreamColorName,
} from "#/core/apps/schedule/sub/stream/color";

const ALL = Object.values(ScheduleStreamColor);

describe("stream colours", () => {
  it("names each colour after itself", () => {
    for (const color of ALL) {
      expect(scheduleStreamColorName(color).toLowerCase()).toBe(color);
    }
  });

  it("gives each colour its own hex code", () => {
    const codes = ALL.map((color) => scheduleStreamColorHex(color));

    expect(new Set(codes).size).toBe(ALL.length);
    for (const code of codes) {
      expect(code).toMatch(/^#[0-9a-f]{6}$/u);
    }
    expect(scheduleStreamColorHex(ScheduleStreamColor.BLUE)).toBe("#2196f3");
    expect(scheduleStreamColorHex(ScheduleStreamColor.BLUE, "normal")).toBe(
      "#2196f3",
    );
  });

  it("makes a colour lighter or darker, within what a byte holds", () => {
    expect(scheduleStreamColorHex(ScheduleStreamColor.BLUE, "lighter")).toBe(
      "#3fb4ff",
    );
    expect(scheduleStreamColorHex(ScheduleStreamColor.BLUE, "darker")).toBe(
      "#0378d5",
    );
    expect(scheduleStreamColorHex(ScheduleStreamColor.CYAN, "darker")).toBe(
      "#009eb6",
    );
  });

  it("writes on light colours in black and on dark ones in white", () => {
    expect(scheduleStreamColorContrastingHex(ScheduleStreamColor.YELLOW)).toBe(
      "#000000",
    );
    expect(scheduleStreamColorContrastingHex(ScheduleStreamColor.BLUE)).toBe(
      "#ffffff",
    );
    for (const color of ALL) {
      expect(["#000000", "#ffffff"]).toContain(
        scheduleStreamColorContrastingHex(color),
      );
    }
  });
});
