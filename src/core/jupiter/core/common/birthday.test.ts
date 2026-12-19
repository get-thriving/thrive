import type { Birthday } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  birthdayFromParts,
  compareBirthdaysNaturally,
  daysInBirthdayMonth,
  dueMonthToStr,
  extractBirthday,
} from "#/core/common/birthday";

describe("extractBirthday", () => {
  it("reads the day and the month", () => {
    expect(extractBirthday("3 Nov" as Birthday)).toEqual({ day: 3, month: 11 });
  });
});

describe("birthdayFromParts", () => {
  it("writes the day and the month the way the WebAPI reads them", () => {
    expect(birthdayFromParts(29, 2)).toBe("29 Feb");
  });

  it("goes back to the parts it was made from", () => {
    expect(extractBirthday(birthdayFromParts(12, 9))).toEqual({
      day: 12,
      month: 9,
    });
  });
});

describe("daysInBirthdayMonth", () => {
  it("gives February 29 days, since some are born on the 29th", () => {
    expect(daysInBirthdayMonth(2)).toBe(29);
  });

  it("gives the short months 30 days and the long ones 31", () => {
    expect(daysInBirthdayMonth(4)).toBe(30);
    expect(daysInBirthdayMonth(11)).toBe(30);
    expect(daysInBirthdayMonth(1)).toBe(31);
    expect(daysInBirthdayMonth(12)).toBe(31);
  });
});

describe("dueMonthToStr", () => {
  it("names the month", () => {
    expect(dueMonthToStr(1)).toBe("Jan");
    expect(dueMonthToStr(12)).toBe("Dec");
  });
});

describe("compareBirthdaysNaturally", () => {
  it("orders by month, then by day", () => {
    const birthdays = ["3 Nov", "12 Feb", "1 Nov"] as Birthday[];

    expect([...birthdays].sort(compareBirthdaysNaturally)).toEqual([
      "12 Feb",
      "1 Nov",
      "3 Nov",
    ]);
  });
});
