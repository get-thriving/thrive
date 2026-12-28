import type { RecurringTaskGenParams } from "@jupiter/webapi-client";
import { Difficulty, Eisen, RecurringTaskPeriod } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import type { RecurringTaskSyncValues } from "#/core/common/sync-change";
import { NOT_SET, SyncChanges, shownValue } from "#/core/common/sync-change";

const PARAMS: RecurringTaskGenParams = {
  period: RecurringTaskPeriod.WEEKLY,
  eisen: Eisen.REGULAR,
  difficulty: Difficulty.EASY,
};

const BEFORE: RecurringTaskSyncValues = {
  name: "Water the plants",
  is_key: false,
  gen_params: PARAMS,
};

describe("shownValue", () => {
  it("says a missing value is not set", () => {
    expect([null, undefined, ""].map(shownValue)).toEqual([
      NOT_SET,
      NOT_SET,
      NOT_SET,
    ]);
    expect(shownValue(3)).toBe("3");
  });
});

describe("SyncChanges", () => {
  it("lists nothing when nothing its tasks copy changed", () => {
    expect(new SyncChanges().addRecurringTask(BEFORE, BEFORE).all).toEqual([]);
  });

  it("lists each field its tasks copy, in the editors' order", () => {
    const changes = new SyncChanges().addRecurringTask(BEFORE, {
      name: "Feed the cat",
      is_key: true,
      gen_params: {
        ...PARAMS,
        eisen: Eisen.URGENT,
        difficulty: Difficulty.HARD,
        actionable_from_day: 2,
        due_at_day: 5,
        due_at_month: 3,
        skip_rule: "even",
      },
    }).all;

    expect(changes.map((change) => change.what)).toEqual([
      "Name",
      "Key",
      "Eisenhower",
      "Difficulty",
      "Actionable from",
      "Due at",
      "Skip rule",
    ]);
    expect(changes[1]).toEqual({ what: "Key", from: "no", to: "yes" });
    expect(changes[4]).toEqual({
      what: "Actionable from",
      from: NOT_SET,
      to: "day 2",
    });
    expect(changes[5].to).toBe("month 3, day 5");
    expect(changes[6]).toEqual({
      what: "Skip rule",
      from: NOT_SET,
      to: "even",
    });
  });

  it("takes other changes after those", () => {
    expect(new SyncChanges().add("Repeats", "once", "twice").all).toEqual([
      { what: "Repeats", from: "once", to: "twice" },
    ]);
  });
});
