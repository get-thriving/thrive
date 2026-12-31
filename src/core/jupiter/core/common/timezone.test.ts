import type { ADate, Timezone } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  MAX_ADDITIONAL_TIMEZONES,
  timezoneHourLabel,
  timezoneOffsetMinutes,
  timezoneShortName,
} from "#/core/common/timezone";

function tz(name: string): Timezone {
  return name as Timezone;
}

describe("timezones", () => {
  it("shows two more besides the user's own", () => {
    expect(MAX_ADDITIONAL_TIMEZONES).toBe(2);
  });

  it("names a timezone by its last part", () => {
    expect(timezoneShortName(tz("Europe/Bucharest"))).toBe("Bucharest");
    expect(timezoneShortName(tz("America/Argentina/Buenos_Aires"))).toBe(
      "Buenos Aires",
    );
    expect(timezoneShortName(tz("UTC"))).toBe("UTC");
  });

  it("says how far ahead another timezone runs on a day", () => {
    const summer = "2026-06-15" as ADate;
    const winter = "2026-01-15" as ADate;

    expect(
      timezoneOffsetMinutes(tz("Europe/Bucharest"), tz("UTC"), summer),
    ).toBe(180);
    expect(
      timezoneOffsetMinutes(tz("Europe/Bucharest"), tz("UTC"), winter),
    ).toBe(120);
    expect(
      timezoneOffsetMinutes(
        tz("America/New_York"),
        tz("Europe/London"),
        summer,
      ),
    ).toBe(-300);
    expect(timezoneOffsetMinutes(tz("Asia/Kolkata"), tz("UTC"), summer)).toBe(
      330,
    );
  });

  it("reads the day of a daylight saving switch at midday", () => {
    // Europe moves its clocks on the last Sunday of March.
    expect(
      timezoneOffsetMinutes(
        tz("Europe/Bucharest"),
        tz("UTC"),
        "2026-03-29" as ADate,
      ),
    ).toBe(180);
  });

  it("takes an unknown timezone as no offset", () => {
    expect(
      timezoneOffsetMinutes(
        tz("Nowhere/Atall"),
        tz("UTC"),
        "2026-06-15" as ADate,
      ),
    ).toBe(0);
    expect(
      timezoneOffsetMinutes(
        tz("UTC"),
        tz("Nowhere/Atall"),
        "2026-06-15" as ADate,
      ),
    ).toBe(0);
  });

  it("reads the clock in another timezone, around midnight too", () => {
    expect(timezoneHourLabel(9, 0)).toBe("09:00");
    expect(timezoneHourLabel(9, 330)).toBe("14:30");
    expect(timezoneHourLabel(22, 180)).toBe("01:00");
    expect(timezoneHourLabel(2, -300)).toBe("21:00");
  });
});
