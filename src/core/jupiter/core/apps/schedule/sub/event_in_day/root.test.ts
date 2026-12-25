import type { ScheduleEventInDay } from "@jupiter/webapi-client";
import { ScheduleStreamSource } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { isCorePropertyEditable } from "#/core/apps/schedule/sub/event_in_day/root";

describe("isCorePropertyEditable", () => {
  it("lets the user edit only what they made, not what a calendar feeds in", () => {
    expect(
      isCorePropertyEditable({
        source: ScheduleStreamSource.USER,
      } as ScheduleEventInDay),
    ).toBe(true);
    expect(
      isCorePropertyEditable({
        source: ScheduleStreamSource.EXTERNAL_ICAL,
      } as ScheduleEventInDay),
    ).toBe(false);
  });
});
