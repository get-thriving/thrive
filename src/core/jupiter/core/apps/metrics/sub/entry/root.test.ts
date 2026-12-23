import type { ADate, MetricEntry } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { metricEntryName } from "#/core/apps/metrics/sub/entry/root";

describe("metricEntryName", () => {
  it("says the value and the day it was taken", () => {
    expect(
      metricEntryName({
        value: 72.5,
        collection_time: "2026-06-15" as ADate,
      } as MetricEntry),
    ).toBe("72.5 at 2026-06-15");
  });
});
