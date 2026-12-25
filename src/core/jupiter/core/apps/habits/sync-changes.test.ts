import type {
  Habit,
  HabitName,
  RecurringTaskSkipRule,
  Timestamp,
} from "@jupiter/webapi-client";
import {
  Difficulty,
  Eisen,
  HabitRepeatsStrategy,
  RecurringTaskPeriod,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  habitPutBackUpdateArgs,
  habitSyncChanges,
} from "#/core/apps/habits/sync-changes";
import { aHabitOf } from "#/core/apps/habits/testing/habit";

const SYNCED = aHabitOf("7", "Read a book", RecurringTaskPeriod.YEARLY);

/** The habit as edited since, its tasks as they were. */
function edited(changes: Partial<Habit>): Habit {
  return {
    ...SYNCED,
    ...changes,
    sync_pending_since: "2026-06-02T09:00:00Z" as Timestamp,
  };
}

describe("habitSyncChanges", () => {
  it("is nothing for a habit as its tasks have it", () => {
    expect(habitSyncChanges(SYNCED)).toEqual([]);
  });

  it("names each field the tasks copy that changed, from what to what", () => {
    const habit = edited({
      name: "Read two books" as HabitName,
      is_key: true,
      gen_params: {
        ...SYNCED.gen_params,
        eisen: Eisen.URGENT,
        difficulty: Difficulty.HARD,
        actionable_from_day: 3,
        actionable_from_month: 2,
        due_at_day: 9,
        skip_rule: "odd" as RecurringTaskSkipRule,
      },
      repeats_strategy: HabitRepeatsStrategy.SPREAD_OUT_NO_OVERLAP,
      repeats_in_period_count: 3,
    });

    expect(habitSyncChanges(habit)).toEqual([
      { what: "Name", from: "Read a book", to: "Read two books" },
      { what: "Key", from: "no", to: "yes" },
      { what: "Eisenhower", from: "Regular", to: "Urgent" },
      { what: "Difficulty", from: "Easy", to: "Hard" },
      { what: "Actionable from", from: "not set", to: "month 2, day 3" },
      { what: "Due at", from: "not set", to: "day 9" },
      { what: "Skip rule", from: "not set", to: "odd" },
      { what: "Repeats", from: "once", to: "3 times, spread out" },
    ]);
  });

  it("leaves out what the tasks don't copy", () => {
    const habit = edited({ suspended: true, stack_ref_id: "s1" });

    expect(habitSyncChanges(habit)).toEqual([]);
  });
});

describe("habitPutBackUpdateArgs", () => {
  it("puts back what the tasks have, and changes nothing else", () => {
    const habit = edited({
      name: "Read two books" as HabitName,
      gen_params: { ...SYNCED.gen_params, eisen: Eisen.URGENT },
    });

    expect(habitPutBackUpdateArgs(habit)).toMatchObject({
      ref_id: "7",
      name: { should_change: true, value: "Read a book" },
      is_key: { should_change: true, value: false },
      eisen: { should_change: true, value: Eisen.REGULAR },
      skip_rule: { should_change: true, value: null },
      repeats_strategy: { should_change: true, value: null },
      aspect_ref_id: { should_change: false },
      stack_ref_id: { should_change: false },
      suspended: { should_change: false },
      schedulability: { should_change: false },
    });
  });
});
