import type { Timestamp } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { timestampToDate } from "#/core/common/timestamp";

describe("timestampToDate", () => {
  it("keeps the day of a moment and drops its time", () => {
    const date = timestampToDate("2026-06-15T13:45:10" as Timestamp);

    expect(date.toISODate()).toBe("2026-06-15");
    expect([date.hour, date.minute, date.second]).toEqual([0, 0, 0]);
  });
});
