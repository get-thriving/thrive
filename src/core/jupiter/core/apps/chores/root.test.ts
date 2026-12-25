import type { Chore, ChoreStack } from "@jupiter/webapi-client";
import { Difficulty, Eisen, RecurringTaskPeriod } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  sortChoresNaturally,
  sortChoreStacksNaturally,
} from "#/core/apps/chores/root";

function chore(name: string, extra: Partial<Chore> = {}, gen = {}): Chore {
  return {
    name,
    suspended: false,
    is_key: false,
    ...extra,
    gen_params: {
      period: RecurringTaskPeriod.WEEKLY,
      eisen: Eisen.REGULAR,
      difficulty: Difficulty.EASY,
      ...gen,
    },
  } as Chore;
}

describe("sorting chores", () => {
  it("puts suspended ones last, key ones first, then by period, eisen and difficulty", () => {
    const chores = [
      chore("suspended", { suspended: true, is_key: true }),
      chore("hard", {}, { difficulty: Difficulty.HARD }),
      chore("urgent", {}, { eisen: Eisen.URGENT }),
      chore("daily", {}, { period: RecurringTaskPeriod.DAILY }),
      chore("key", { is_key: true }, { period: RecurringTaskPeriod.YEARLY }),
      chore("plain"),
    ];

    expect(sortChoresNaturally(chores).map((it) => it.name)).toEqual([
      "key",
      "daily",
      "plain",
      "hard",
      "urgent",
      "suspended",
    ]);
    expect(chores[0].name).toBe("suspended");
  });

  it("sorts stacks by period, then name", () => {
    const stacks = [
      { name: "Weekend", period: RecurringTaskPeriod.WEEKLY },
      { name: "Morning", period: RecurringTaskPeriod.DAILY },
      { name: "Errands", period: RecurringTaskPeriod.WEEKLY },
    ] as ChoreStack[];

    expect(sortChoreStacksNaturally(stacks).map((it) => it.name)).toEqual([
      "Morning",
      "Errands",
      "Weekend",
    ]);
  });
});
