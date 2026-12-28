import { Difficulty, Eisen, RecurringTaskPeriod } from "@jupiter/webapi-client";
import type { RecurringTaskGenParams } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  metricPutBackUpdateArgs,
  metricSyncChanges,
} from "#/core/apps/metrics/sync-changes";
import { aMetric } from "#/core/apps/metrics/testing/metric";

const WEEKLY = {
  period: RecurringTaskPeriod.WEEKLY,
  eisen: Eisen.REGULAR,
  difficulty: Difficulty.EASY,
} as RecurringTaskGenParams;

function moved(
  was: RecurringTaskGenParams | null,
  is: RecurringTaskGenParams | null,
  name = "Weight",
) {
  return aMetric("1", {
    name: name as never,
    collection_params: is,
    synced: {
      name: "Weight" as never,
      collection_params: was,
      synced_time: "2026-06-01T09:00:00Z" as never,
    },
  });
}

describe("metricSyncChanges", () => {
  it("is nothing for a metric as its tasks have it", () => {
    expect(metricSyncChanges(aMetric("1"))).toEqual([]);
  });

  it("starts the tasks, with the name they will have", () => {
    expect(metricSyncChanges(moved(null, WEEKLY, "Body weight"))).toEqual([
      { what: "Collected", from: "not collected", to: "Weekly" },
      { what: "Name", from: "Weight", to: "Body weight" },
    ]);
  });

  it("stops them, whatever else changed", () => {
    expect(metricSyncChanges(moved(WEEKLY, null, "Body weight"))).toEqual([
      { what: "Collected", from: "Weekly", to: "not collected" },
    ]);
  });

  it("lists each field the tasks copy that changed", () => {
    expect(
      metricSyncChanges(moved(WEEKLY, { ...WEEKLY, eisen: Eisen.URGENT })),
    ).toEqual([{ what: "Eisenhower", from: "Regular", to: "Urgent" }]);
  });
});

describe("metricPutBackUpdateArgs", () => {
  it("puts back what the tasks were made from, and nothing else", () => {
    const args = metricPutBackUpdateArgs(moved(WEEKLY, null, "Body weight"));

    expect(args).toMatchObject({
      ref_id: "1",
      name: { should_change: true, value: "Weight" },
      is_key: { should_change: false },
      collection_period: {
        should_change: true,
        value: RecurringTaskPeriod.WEEKLY,
      },
      collection_eisen: { should_change: true, value: Eisen.REGULAR },
      collection_due_at_day: { should_change: true, value: null },
      schedulability: { should_change: false },
    });
  });

  it("stops the collection when there was none", () => {
    expect(
      metricPutBackUpdateArgs(moved(null, WEEKLY)).collection_period,
    ).toEqual({ should_change: true, value: null });
  });
});
