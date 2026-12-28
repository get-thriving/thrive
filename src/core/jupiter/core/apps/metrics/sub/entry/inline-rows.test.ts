import { describe, expect, it } from "vitest";

import {
  METRIC_ENTRY_ROWS,
  MetricEntryRowFormSchema,
  metricEntryCollectionTimeProblem,
  metricEntryRowFields,
  metricEntryRowUpdateArgs,
  metricEntryRowValues,
  metricEntryValueProblem,
} from "#/core/apps/metrics/sub/entry/inline-rows";
import { aMetricEntry } from "#/core/apps/metrics/testing/metric-entry";

describe("the metric entry rows", () => {
  it("are the day and the value", () => {
    expect(METRIC_ENTRY_ROWS).toEqual(["collection-time", "value"]);
    expect(metricEntryRowValues(aMetricEntry("3"))).toEqual({
      collectionTime: "2026-06-12",
      value: "72.5",
    });
    expect(metricEntryRowFields.collectionTime("2026-06-13")).toEqual({
      collectionTime: "2026-06-13",
    });
    expect(metricEntryRowFields.value("70")).toEqual({ value: "70" });
  });

  it("hold back what the WebAPI would refuse", () => {
    expect(metricEntryCollectionTimeProblem("")).toBe(
      "An entry needs the day it was collected",
    );
    expect(metricEntryCollectionTimeProblem("2026-06-13")).toBeNull();
    expect(metricEntryValueProblem(" ")).toBe("An entry needs a number");
    expect(metricEntryValueProblem("abc")).toBe("An entry needs a number");
    expect(metricEntryValueProblem("-1.5")).toBeNull();
  });

  it("change only what they post", () => {
    expect(
      metricEntryRowUpdateArgs(
        "3",
        MetricEntryRowFormSchema.parse({
          row: "collection-time",
          collectionTime: "2026-06-13",
        }),
      ),
    ).toEqual({
      ref_id: "3",
      collection_time: { should_change: true, value: "2026-06-13" },
      value: { should_change: false },
    });
    expect(
      metricEntryRowUpdateArgs(
        "3",
        MetricEntryRowFormSchema.parse({ row: "value", value: "70.25" }),
      ),
    ).toEqual({
      ref_id: "3",
      collection_time: { should_change: false },
      value: { should_change: true, value: 70.25 },
    });
  });
});
