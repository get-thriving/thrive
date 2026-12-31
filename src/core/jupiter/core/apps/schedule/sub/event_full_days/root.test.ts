import type { ScheduleEventFullDays } from "@jupiter/webapi-client";
import { ScheduleStreamSource } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { isCorePropertyEditable } from "#/core/apps/schedule/sub/event_full_days/root";

describe("isCorePropertyEditable", () => {
  it("lets the user edit only what they made, not what a calendar feeds in", () => {
    expect(
      isCorePropertyEditable({
        source: ScheduleStreamSource.USER,
      } as ScheduleEventFullDays),
    ).toBe(true);
    expect(
      isCorePropertyEditable({
        source: ScheduleStreamSource.EXTERNAL_ICAL,
      } as ScheduleEventFullDays),
    ).toBe(false);
  });
});
