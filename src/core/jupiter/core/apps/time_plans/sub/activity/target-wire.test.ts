import type { EntityLink } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  isTimePlanActivityBigPlanTarget,
  isTimePlanActivityChoreStackTarget,
  isTimePlanActivityChoreTarget,
  isTimePlanActivityHabitStackTarget,
  isTimePlanActivityHabitTarget,
  isTimePlanActivityInboxTaskTarget,
  isTimePlanActivityTodoTaskTarget,
  timePlanActivityTargetSortOrder,
} from "#/core/apps/time_plans/sub/activity/target-wire";

function link(text: string): EntityLink {
  return text as EntityLink;
}

const TARGETS = [
  "TodoTask:std:1",
  "HabitStack:std:1",
  "Habit:std:1",
  "ChoreStack:std:1",
  "Chore:std:1",
  "BigPlan:std:1",
  "InboxTask:std:1",
].map(link);

describe("activity targets", () => {
  it("tells the kind of each target apart", () => {
    const checks = [
      isTimePlanActivityTodoTaskTarget,
      isTimePlanActivityHabitStackTarget,
      isTimePlanActivityHabitTarget,
      isTimePlanActivityChoreStackTarget,
      isTimePlanActivityChoreTarget,
      isTimePlanActivityBigPlanTarget,
      isTimePlanActivityInboxTaskTarget,
    ];

    for (const [index, check] of checks.entries()) {
      expect(TARGETS.filter(check)).toEqual([TARGETS[index]]);
    }
  });

  it("orders todos, habit stacks, habits, chore stacks, chores, big plans, inbox tasks", () => {
    expect(TARGETS.map(timePlanActivityTargetSortOrder)).toEqual([
      0, 1, 2, 3, 4, 5, 6,
    ]);
    expect(timePlanActivityTargetSortOrder(link("Metric:std:1"))).toBe(7);
  });
});
