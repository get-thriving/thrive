import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  periodAllowsAspectsInNote,
  periodAllowsGoalsInNote,
} from "#/core/apps/life_plan/note-sections";

const ALL = [
  RecurringTaskPeriod.DAILY,
  RecurringTaskPeriod.WEEKLY,
  RecurringTaskPeriod.MONTHLY,
  RecurringTaskPeriod.QUARTERLY,
  RecurringTaskPeriod.YEARLY,
];

describe("life plan sections of a note", () => {
  it("shows aspects from a month up, and goals from a quarter up", () => {
    expect(ALL.filter(periodAllowsAspectsInNote)).toEqual(ALL.slice(2));
    expect(ALL.filter(periodAllowsGoalsInNote)).toEqual(ALL.slice(3));
  });
});
