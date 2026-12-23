import type {
  ADate,
  EntityLink,
  RecurringTaskGenParams,
} from "@jupiter/webapi-client";
import {
  Difficulty,
  Eisen,
  InboxTaskStatus,
  RecurringTaskPeriod,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  groupInboxTasksByOwnerRefId,
  recurringTargetPeriodProgress,
} from "#/core/apps/time_plans/recurring-target-progress";
import { HABIT } from "#/core/common/sub/inbox_tasks/parent-link-namespace";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";

const WEEKLY: RecurringTaskGenParams = {
  period: RecurringTaskPeriod.WEEKLY,
  eisen: Eisen.REGULAR,
  difficulty: Difficulty.EASY,
};

// A Monday in week 25 of 2026.
const TODAY = "2026-06-15" as ADate;
const THIS_WEEK = "2026,Q2,Jun,W25";
const LAST_WEEK = "2026,Q2,Jun,W24";

describe("groupInboxTasksByOwnerRefId", () => {
  it("groups the tasks of one kind of owner by owner", () => {
    const tasks = [
      anInboxTask("1", { owner: "Habit:std:7" as EntityLink }),
      anInboxTask("2", { owner: "Habit:std:8" as EntityLink }),
      anInboxTask("3", { owner: "Habit:std:7" as EntityLink }),
      anInboxTask("4", { owner: "Chore:std:7" as EntityLink }),
    ];

    const byOwner = groupInboxTasksByOwnerRefId(tasks, HABIT);

    expect([...byOwner.keys()]).toEqual(["7", "8"]);
    expect(byOwner.get("7")?.map((task) => task.ref_id)).toEqual(["1", "3"]);
  });
});

describe("recurringTargetPeriodProgress", () => {
  it("counts this period's tasks and what is left over from before", () => {
    const tasks = [
      anInboxTask("done", {
        recurring_timeline: THIS_WEEK,
        status: InboxTaskStatus.DONE,
      }),
      anInboxTask("not done", {
        recurring_timeline: THIS_WEEK,
        status: InboxTaskStatus.NOT_DONE,
      }),
      anInboxTask("open", { recurring_timeline: THIS_WEEK }),
      anInboxTask("leftover", {
        recurring_timeline: LAST_WEEK,
        due_date: "2026-06-14" as ADate,
      }),
      anInboxTask("finished before", {
        recurring_timeline: LAST_WEEK,
        status: InboxTaskStatus.DONE,
      }),
    ];

    expect(recurringTargetPeriodProgress(tasks, WEEKLY, TODAY)).toEqual({
      generatedCount: 4,
      doneCount: 1,
      nextDueDate: "2026-06-14",
    });
  });

  it("is next due at the end of the period when nothing is left over", () => {
    expect(recurringTargetPeriodProgress([], WEEKLY, TODAY)).toEqual({
      generatedCount: 0,
      doneCount: 0,
      nextDueDate: "2026-06-21",
    });
  });

  it("is next due on the earliest of the leftover tasks that have a date", () => {
    const tasks = [
      anInboxTask("undated", { recurring_timeline: LAST_WEEK }),
      anInboxTask("later", {
        recurring_timeline: LAST_WEEK,
        due_date: "2026-06-10" as ADate,
      }),
      anInboxTask("earlier", {
        recurring_timeline: "2026,Q2,Jun,W23",
        due_date: "2026-06-07" as ADate,
      }),
    ];

    expect(
      recurringTargetPeriodProgress(tasks, WEEKLY, TODAY).nextDueDate,
    ).toBe("2026-06-07");
  });
});
