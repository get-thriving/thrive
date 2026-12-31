import type {
  AspectSummary,
  Habit,
  HabitStack,
  HabitSummary,
} from "@jupiter/webapi-client";
import { Difficulty, Eisen, RecurringTaskPeriod } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  sortHabitsNaturally,
  sortHabitStacksNaturally,
  sortHabitSummariesByAspectAndPeriod,
  sortHabitSummariesByPeriod,
} from "#/core/apps/habits/root";

function habit(name: string, extra: Partial<Habit> = {}, gen = {}): Habit {
  return {
    name,
    suspended: false,
    is_key: false,
    ...extra,
    gen_params: {
      period: RecurringTaskPeriod.DAILY,
      eisen: Eisen.REGULAR,
      difficulty: Difficulty.EASY,
      ...gen,
    },
  } as Habit;
}

function summary(
  name: string,
  aspect: string,
  period: RecurringTaskPeriod,
): HabitSummary {
  return { name, aspect_ref_id: aspect, period } as HabitSummary;
}

function names(items: { name: string }[]): string[] {
  return items.map((item) => item.name);
}

describe("sorting habits", () => {
  it("puts suspended ones last, key ones first, then by period, eisen and difficulty", () => {
    const habits = [
      habit("suspended", { suspended: true }),
      habit("weekly", {}, { period: RecurringTaskPeriod.WEEKLY }),
      habit("important", {}, { eisen: Eisen.IMPORTANT }),
      habit("medium", {}, { difficulty: Difficulty.MEDIUM }),
      habit("key", { is_key: true }, { period: RecurringTaskPeriod.YEARLY }),
    ];

    expect(names(sortHabitsNaturally(habits))).toEqual([
      "key",
      "medium",
      "important",
      "weekly",
      "suspended",
    ]);
  });

  it("sorts summaries by the order of their aspects, then by period", () => {
    const aspects = [{ ref_id: "b" }, { ref_id: "a" }] as AspectSummary[];
    const habits = [
      summary("a-weekly", "a", RecurringTaskPeriod.WEEKLY),
      summary("a-daily", "a", RecurringTaskPeriod.DAILY),
      summary("b-monthly", "b", RecurringTaskPeriod.MONTHLY),
    ];

    expect(names(sortHabitSummariesByAspectAndPeriod(habits, aspects))).toEqual(
      ["b-monthly", "a-daily", "a-weekly"],
    );
    expect(names(sortHabitSummariesByPeriod(habits))).toEqual([
      "a-daily",
      "a-weekly",
      "b-monthly",
    ]);
  });

  it("sorts stacks by period, then name", () => {
    const stacks = [
      { name: "Evening", period: RecurringTaskPeriod.DAILY },
      { name: "Sunday", period: RecurringTaskPeriod.WEEKLY },
      { name: "Dawn", period: RecurringTaskPeriod.DAILY },
    ] as HabitStack[];

    expect(names(sortHabitStacksNaturally(stacks))).toEqual([
      "Dawn",
      "Evening",
      "Sunday",
    ]);
  });
});
