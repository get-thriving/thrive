import type { ADate, BigPlan, TimePlan } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  type ChapterForSuggestions,
  getSuggestedDatesForBigPlanActionableDate,
  getSuggestedDatesForBigPlanDueDate,
  getSuggestedDatesForBigPlanMilestoneDate,
  getSuggestedDatesForInboxTaskActionableDate,
  getSuggestedDatesForInboxTaskDueDate,
  getSuggestedDatesForTodoTaskActionableDate,
  getSuggestedDatesForTodoTaskDueDate,
  type SuggestedDate,
} from "#/core/common/suggested-date";

// A Monday in the middle of the second quarter.
const TODAY = "2026-05-11" as ADate;

const TIME_PLAN = {
  start_date: "2026-05-04",
  end_date: "2026-05-10",
} as TimePlan;

const BIG_PLAN = {
  actionable_date: "2026-04-01",
  due_date: "2026-09-30",
} as BigPlan;

const CHAPTERS: ChapterForSuggestions[] = [
  {
    name: "Moving",
    start_date: "2026-07-01" as ADate,
    end_date: "2026-08-31" as ADate,
  },
];

function table(dates: SuggestedDate[]): [string, string][] {
  return dates.map((suggested) => [suggested.label, suggested.date]);
}

describe("suggested dates", () => {
  it("suggests when an inbox task may start", () => {
    expect(table(getSuggestedDatesForInboxTaskActionableDate(TODAY))).toEqual([
      ["Today", "2026-05-11"],
      ["Start of the next week", "2026-05-18"],
      ["Start of the next month", "2026-06-01"],
    ]);
    expect(
      table(
        getSuggestedDatesForInboxTaskActionableDate(TODAY, BIG_PLAN, TIME_PLAN),
      ).slice(3),
    ).toEqual([
      ["Parent big plan actionable date", "2026-04-01"],
      ["Associated time plan start date", "2026-05-04"],
    ]);
  });

  it("suggests when an inbox task is due", () => {
    expect(table(getSuggestedDatesForInboxTaskDueDate(TODAY))).toEqual([
      ["Today", "2026-05-11"],
      ["End of the week", "2026-05-17"],
      ["End of the month", "2026-05-31"],
    ]);
    expect(
      table(
        getSuggestedDatesForInboxTaskDueDate(TODAY, BIG_PLAN, TIME_PLAN),
      ).slice(3),
    ).toEqual([
      ["Parent big plan due date", "2026-09-30"],
      ["Associated time plan end date", "2026-05-10"],
    ]);
  });

  it("leaves out a big plan's dates it does not have", () => {
    expect(
      getSuggestedDatesForInboxTaskActionableDate(TODAY, {} as BigPlan),
    ).toHaveLength(3);
    expect(
      getSuggestedDatesForInboxTaskDueDate(TODAY, {} as BigPlan),
    ).toHaveLength(3);
  });

  it("looks past today for the end of a week or month that ends today", () => {
    // A Sunday that is also the last day of the month.
    expect(
      table(getSuggestedDatesForInboxTaskDueDate("2026-05-31" as ADate)),
    ).toEqual([
      ["Today", "2026-05-31"],
      ["End of the week", "2026-06-07"],
      ["End of the month", "2026-06-30"],
    ]);
  });

  it("suggests when a todo may start and is due, by chapter too", () => {
    expect(
      table(
        getSuggestedDatesForTodoTaskActionableDate(TODAY, TIME_PLAN, CHAPTERS),
      ),
    ).toEqual([
      ["Today", "2026-05-11"],
      ["Start of the next week", "2026-05-18"],
      ["Start of the next month", "2026-06-01"],
      ['Start of chapter "Moving"', "2026-07-01"],
      ["Associated time plan start date", "2026-05-04"],
    ]);
    expect(
      table(getSuggestedDatesForTodoTaskDueDate(TODAY, TIME_PLAN, CHAPTERS)),
    ).toEqual([
      ["Today", "2026-05-11"],
      ["End of the week", "2026-05-17"],
      ["End of the month", "2026-05-31"],
      ['End of chapter "Moving"', "2026-08-31"],
      ["Associated time plan end date", "2026-05-10"],
    ]);
    expect(getSuggestedDatesForTodoTaskActionableDate(TODAY)).toHaveLength(3);
    expect(getSuggestedDatesForTodoTaskDueDate(TODAY)).toHaveLength(3);
  });

  it("suggests when a big plan may start, over a longer reach", () => {
    expect(
      table(
        getSuggestedDatesForBigPlanActionableDate(TODAY, TIME_PLAN, CHAPTERS),
      ),
    ).toEqual([
      ["Start of the year", "2026-01-01"],
      ["Start of the quarter", "2026-04-01"],
      ["Start of the month", "2026-05-01"],
      ["Today", "2026-05-11"],
      ["Start of the next month", "2026-06-01"],
      ["Start of the next quarter", "2026-07-01"],
      ['Start of chapter "Moving"', "2026-07-01"],
      ["Associated time plan start date", "2026-05-04"],
    ]);
  });

  it("suggests when a big plan or its milestone is due", () => {
    expect(
      table(getSuggestedDatesForBigPlanDueDate(TODAY, TIME_PLAN, CHAPTERS)),
    ).toEqual([
      ["Today", "2026-05-11"],
      ["End of the month", "2026-05-31"],
      ["End of the quarter", "2026-06-30"],
      ["End of the year", "2026-12-31"],
      ['End of chapter "Moving"', "2026-08-31"],
      ["Associated time plan end date", "2026-05-10"],
    ]);
    expect(getSuggestedDatesForBigPlanMilestoneDate(TODAY)).toEqual(
      getSuggestedDatesForBigPlanDueDate(TODAY),
    );
    expect(getSuggestedDatesForBigPlanActionableDate(TODAY)).toHaveLength(6);
  });
});
