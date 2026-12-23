import type { ADate, Journal } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { sortJournalsNaturally } from "#/core/apps/journals/root";

function journal(
  name: string,
  rightNow: string,
  period: RecurringTaskPeriod,
  archived = false,
): Journal {
  return {
    name,
    right_now: rightNow as ADate,
    period,
    archived,
  } as unknown as Journal;
}

describe("sortJournalsNaturally", () => {
  it("puts the latest first, the shorter period first on a day, archived last", () => {
    const journals = [
      journal("archived", "2026-06-20", RecurringTaskPeriod.DAILY, true),
      journal("old", "2026-06-01", RecurringTaskPeriod.DAILY),
      journal("week", "2026-06-15", RecurringTaskPeriod.WEEKLY),
      journal("day", "2026-06-15", RecurringTaskPeriod.DAILY),
    ];

    expect(sortJournalsNaturally(journals).map((it) => it.name)).toEqual([
      "day",
      "week",
      "old",
      "archived",
    ]);
  });
});
