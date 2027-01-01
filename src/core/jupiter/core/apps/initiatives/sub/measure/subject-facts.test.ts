import {
  MetricDirection,
  NamedEntityTag,
  RecurringTaskPeriod,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import {
  bigPlanFacts,
  isRecurringFacts,
  measureEntryFacts,
  metricFacts,
  smartListFacts,
} from "#/core/apps/initiatives/sub/measure/subject-facts";
import {
  aCheckEntry,
  aGymEntry,
  aMealsEntry,
  aPlaysEntry,
  aWeightEntry,
} from "#/core/apps/initiatives/testing/initiative";
import { aMetric } from "#/core/apps/metrics/testing/metric";
import { aMetricEntry } from "#/core/apps/metrics/testing/metric-entry";
import { aSmartList } from "#/core/apps/smart_lists/testing/smart-list";
import { aSmartListItem } from "#/core/apps/smart_lists/testing/smart-list-item";

describe("what a metric starts from", () => {
  const metric = aMetric("21");
  const entries = [
    aMetricEntry("3", { value: 88, collection_time: "2026-03-01" }),
    aMetricEntry("1", { value: 95, collection_time: "2025-11-01" }),
    aMetricEntry("2", { value: 93, collection_time: "2026-01-01" }),
  ];
  const startValue = (start: string, of = entries) =>
    metricFacts(metric, of, start).startValue;

  it("is its last entry by the start", () => {
    expect(startValue("2026-01-01")).toBe(93);
    expect(startValue("2025-12-01")).toBe(95);
  });

  it("is its first when they all come after, if there is one", () => {
    expect(startValue("2025-01-01")).toBe(95);
    expect(startValue("2026-01-01", [])).toBeNull();
  });
});

it("counts what is done of a list", () => {
  const items = [true, false, true].map((isDone, index) =>
    aSmartListItem(String(index), { is_done: isDone }),
  );
  expect(smartListFacts(aSmartList("25"), items)).toMatchObject({
    done: 2,
    all: 3,
  });
});

it("knows when a big plan is due, if it is", () => {
  expect(bigPlanFacts(aBigPlan("24", "Move")).dueDate).toBeNull();
  expect(
    bigPlanFacts(aBigPlan("24", "Move", { due_date: "2026-08-01" })).dueDate,
  ).toBe("2026-08-01");
});

describe("measureEntryFacts", () => {
  it.each([
    [
      aWeightEntry(),
      {
        tag: NamedEntityTag.METRIC,
        refId: "21",
        name: "Weight",
        direction: MetricDirection.DOWN_IS_GOOD,
        startValue: 95,
      },
    ],
    [
      aPlaysEntry(),
      {
        tag: NamedEntityTag.SMART_LIST,
        refId: "25",
        name: "Famous plays",
        done: 4,
        all: 10,
      },
    ],
    [
      aCheckEntry(),
      {
        tag: NamedEntityTag.BIG_PLAN,
        refId: "24",
        name: "Medical check",
        dueDate: null,
      },
    ],
    [
      aGymEntry(),
      {
        tag: NamedEntityTag.HABIT,
        refId: "22",
        name: "Go to the gym",
        period: RecurringTaskPeriod.WEEKLY,
        repeats: 3,
      },
    ],
    [
      aMealsEntry(),
      {
        tag: NamedEntityTag.CHORE,
        refId: "23",
        name: "Plan the meals",
        period: RecurringTaskPeriod.WEEKLY,
        repeats: 1,
      },
    ],
  ])("says what an entry is of", (entry, facts) => {
    expect(measureEntryFacts(entry)).toEqual(facts);
    expect(isRecurringFacts(facts as never)).toBe("period" in facts);
  });

  it("does without the progress, and without what can't be seen", () => {
    expect(
      measureEntryFacts({ ...aWeightEntry(), progress: null }),
    ).toMatchObject({ startValue: null });
    expect(
      measureEntryFacts({ ...aPlaysEntry(), progress: null }),
    ).toMatchObject({ done: 0, all: 0 });
    expect(measureEntryFacts({ ...aGymEntry(), habit: null })).toBeNull();
  });
});
