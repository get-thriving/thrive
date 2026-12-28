import {
  Difficulty,
  Eisen,
  MetricDirection,
  RecurringTaskPeriod,
  Schedulability,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  METRIC_ROWS,
  MetricRowFormSchema,
  SYNCED_METRIC_ROWS,
  metricNameProblem,
  metricRowFields,
  metricRowUpdateArgs,
  metricRowValues,
} from "#/core/apps/metrics/inline-rows";
import { aMetric } from "#/core/apps/metrics/testing/metric";

describe("metricRowValues", () => {
  it("shows a metric that is not collected with the defaults", () => {
    expect(metricRowValues(aMetric("1"))).toMatchObject({
      name: "Weight",
      key: false,
      icon: "",
      direction: MetricDirection.DOWN_IS_GOOD,
      collection: "none",
      eisen: Eisen.REGULAR,
      difficulty: Difficulty.EASY,
      window: {
        actionableFromDay: null,
        actionableFromMonth: null,
        dueAtDay: null,
        dueAtMonth: null,
      },
    });
  });

  it("shows how a collected one is collected", () => {
    const values = metricRowValues(
      aMetric("1", {
        icon: "⚖️" as never,
        collection_params: {
          period: RecurringTaskPeriod.MONTHLY,
          eisen: Eisen.IMPORTANT,
          difficulty: Difficulty.HARD,
          due_at_day: 3 as never,
        } as never,
      }),
    );

    expect(values).toMatchObject({
      icon: "⚖️",
      collection: RecurringTaskPeriod.MONTHLY,
      eisen: Eisen.IMPORTANT,
      difficulty: Difficulty.HARD,
    });
    expect(values.window.dueAtDay).toBe(3);
  });
});

describe("metricRowFields", () => {
  it("posts each row as the form has it", () => {
    expect(metricRowFields.key(true)).toEqual({ isKey: "true" });
    expect(metricRowFields.key(false)).toEqual({ isKey: "false" });
    expect(metricRowFields.icon("")).toEqual({ icon: "" });
    expect(metricRowFields.direction(MetricDirection.NONE)).toEqual({
      metricDirection: MetricDirection.NONE,
    });
    expect(metricRowFields.collection("none")).toEqual({
      collectionPeriod: "none",
    });
    expect(metricRowFields.eisen(Eisen.URGENT)).toEqual({
      collectionEisen: Eisen.URGENT,
    });
    expect(metricRowFields.difficulty(Difficulty.MEDIUM)).toEqual({
      collectionDifficulty: Difficulty.MEDIUM,
    });
    expect(
      metricRowFields.window({
        actionableFromDay: 2 as never,
        actionableFromMonth: null,
        dueAtDay: null,
        dueAtMonth: 4 as never,
      }),
    ).toEqual({
      collectionActionableFromDay: "2",
      collectionActionableFromMonth: "",
      collectionDueAtDay: "",
      collectionDueAtMonth: "4",
    });
    expect(
      metricRowFields.calendar({
        schedulability: Schedulability.NOT_SCHEDULABLE,
        eventDurationMins: null,
        eventCount: 2,
      }),
    ).toEqual({
      schedulability: Schedulability.NOT_SCHEDULABLE,
      schedulingEventDurationMins: "",
      schedulingEventCount: "2",
    });
  });
});

describe("metricNameProblem", () => {
  it("is an empty name", () => {
    expect(metricNameProblem(" ")).toBe("A metric needs a name");
    expect(metricNameProblem("Weight")).toBeNull();
  });
});

describe("metricRowUpdateArgs", () => {
  const changed = (form: Record<string, string>) =>
    Object.fromEntries(
      Object.entries(
        metricRowUpdateArgs("1", MetricRowFormSchema.parse(form)),
      ).filter(
        ([field, action]) =>
          field !== "ref_id" &&
          (action as { should_change: boolean }).should_change,
      ),
    );

  it("knows which rows the tasks copy", () => {
    expect(METRIC_ROWS.filter((row) => SYNCED_METRIC_ROWS.has(row))).toEqual([
      "name",
      "collection",
      "eisen",
      "difficulty",
      "window",
    ]);
  });

  it.each([
    [
      { row: "name", name: "Body weight" },
      { name: { should_change: true, value: "Body weight" } },
    ],
    [
      { row: "key", isKey: "true" },
      { is_key: { should_change: true, value: true } },
    ],
    [{ row: "icon", icon: "" }, { icon: { should_change: true, value: null } }],
    [{ row: "icon" }, { icon: { should_change: true, value: null } }],
    [
      { row: "icon", icon: "⚖️" },
      { icon: { should_change: true, value: "⚖️" } },
    ],
    [
      { row: "direction", metricDirection: MetricDirection.UP_IS_GOOD },
      {
        metric_direction: {
          should_change: true,
          value: MetricDirection.UP_IS_GOOD,
        },
      },
    ],
    [
      { row: "collection", collectionPeriod: "none" },
      {
        collection_period: { should_change: true, value: null },
        collection_actionable_from_day: { should_change: true, value: null },
        collection_actionable_from_month: { should_change: true, value: null },
        collection_due_at_day: { should_change: true, value: null },
        collection_due_at_month: { should_change: true, value: null },
      },
    ],
    [
      { row: "eisen", collectionEisen: Eisen.URGENT },
      { collection_eisen: { should_change: true, value: Eisen.URGENT } },
    ],
    [
      { row: "difficulty", collectionDifficulty: Difficulty.HARD },
      {
        collection_difficulty: { should_change: true, value: Difficulty.HARD },
      },
    ],
    [
      { row: "window", collectionDueAtDay: "5" },
      {
        collection_actionable_from_day: { should_change: true, value: null },
        collection_actionable_from_month: { should_change: true, value: null },
        collection_due_at_day: { should_change: true, value: 5 },
        collection_due_at_month: { should_change: true, value: null },
      },
    ],
  ])("for %j changes %j", (form, expected) => {
    expect(changed(form)).toEqual(expected);
  });

  it("changes the calendar alone", () => {
    expect(
      Object.keys(
        changed({
          row: "calendar",
          schedulability: Schedulability.NOT_SCHEDULABLE,
        }),
      ),
    ).toEqual([
      "schedulability",
      "scheduling_event_duration_mins",
      "scheduling_event_count",
    ]);
  });
});
