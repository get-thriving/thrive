import type { ScheduleStream } from "@jupiter/webapi-client";
import { ScheduleStreamSource } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { isCorePropertyEditable } from "#/core/apps/schedule/sub/stream/root";

describe("isCorePropertyEditable", () => {
  it("lets the user edit only what they made, not what a calendar feeds in", () => {
    expect(
      isCorePropertyEditable({
        source: ScheduleStreamSource.USER,
      } as ScheduleStream),
    ).toBe(true);
    expect(
      isCorePropertyEditable({
        source: ScheduleStreamSource.EXTERNAL_ICAL,
      } as ScheduleStream),
    ).toBe(false);
  });
});
