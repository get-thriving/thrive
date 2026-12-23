import type {
  AspectSummary,
  BigPlan,
  Chore,
  ChoreStack,
  EntityLink,
  Habit,
  HabitStack,
  TodoTask,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  filterActivitiesForAspect,
  filterActivitiesForAspects,
  goalRefIdForActivity,
  parentActivitiesByTargetRefId,
  type TimePlanActivityGroupingMaps,
} from "#/core/apps/time_plans/sub/activity/group-by-parent";
import { anActivity } from "#/core/apps/time_plans/testing/activity";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";

function owned<T>(refId: string, aspect: string, goal?: string): T {
  return {
    ref_id: refId,
    aspect_ref_id: aspect,
    goal_ref_id: goal ?? null,
  } as T;
}

function byRefId<T extends { ref_id: string }>(...items: T[]): Map<string, T> {
  return new Map(items.map((item) => [item.ref_id, item]));
}

// Habits, chores, big plans and todos count their ids each on their own,
// so the same id points at different things.
const MAPS: TimePlanActivityGroupingMaps = {
  targetBigPlansByRefId: byRefId(owned<BigPlan>("1", "health", "run")),
  targetTodoTasksByRefId: byRefId(owned<TodoTask>("1", "work")),
  targetHabitsByRefId: byRefId(owned<Habit>("1", "health", "sleep")),
  targetHabitStacksByRefId: byRefId(owned<HabitStack>("1", "mind")),
  targetChoreStacksByRefId: byRefId(owned<ChoreStack>("1", "home")),
  targetChoresByRefId: byRefId(owned<Chore>("1", "home", "tidy")),
  targetInboxTasksByRefId: byRefId(
    anInboxTask("10", { owner: "BigPlan:std:1" as EntityLink }),
    anInboxTask("11", { owner: "Chore:std:1" as EntityLink }),
    anInboxTask("12", { owner: "TodoTask:std:1" as EntityLink }),
    anInboxTask("13", { owner: "Habit:std:1" as EntityLink }),
    anInboxTask("14", { owner: "Journal:std:1" as EntityLink }),
  ),
};

const ACTIVITIES = [
  anActivity("plan", "BigPlan:std:1"),
  anActivity("todo", "TodoTask:std:1"),
  anActivity("habit", "Habit:std:1"),
  anActivity("habits", "HabitStack:std:1"),
  anActivity("chores", "ChoreStack:std:1"),
  anActivity("chore", "Chore:std:1"),
  anActivity("plan task", "InboxTask:std:10"),
  anActivity("chore task", "InboxTask:std:11"),
  anActivity("todo task", "InboxTask:std:12"),
  anActivity("habit task", "InboxTask:std:13"),
  anActivity("journal task", "InboxTask:std:14"),
  anActivity("lost task", "InboxTask:std:99"),
  anActivity("lost plan", "BigPlan:std:99"),
];

function names(activities: { ref_id: string }[]): string[] {
  return activities.map((activity) => activity.ref_id);
}

function goalOf(refId: string): string | null {
  const activity = ACTIVITIES.find((it) => it.ref_id === refId);
  if (activity === undefined) {
    throw new Error(refId);
  }
  return goalRefIdForActivity(
    activity,
    MAPS.targetInboxTasksByRefId,
    MAPS.targetBigPlansByRefId,
    MAPS.targetTodoTasksByRefId,
    MAPS.targetHabitsByRefId,
    MAPS.targetChoresByRefId,
    MAPS.targetHabitStacksByRefId,
    MAPS.targetChoreStacksByRefId,
  );
}

describe("activities grouped by their parent", () => {
  it("indexes the activities that can be a parent by their whole target", () => {
    const parents = parentActivitiesByTargetRefId(ACTIVITIES);

    expect([...parents.keys()]).toEqual([
      "BigPlan:std:1",
      "TodoTask:std:1",
      "Habit:std:1",
      "HabitStack:std:1",
      "ChoreStack:std:1",
      "Chore:std:1",
      "BigPlan:std:99",
    ]);
    expect(parents.get("Habit:std:1")?.ref_id).toBe("habit");
  });

  it("keeps the activities of an aspect, through an inbox task's owner too", () => {
    expect(
      names(
        filterActivitiesForAspect(
          ACTIVITIES,
          { ref_id: "health" } as AspectSummary,
          MAPS,
        ),
      ),
    ).toEqual(["plan", "habit", "plan task", "habit task"]);
    expect(
      names(filterActivitiesForAspects(ACTIVITIES, ["home", "work"], MAPS)),
    ).toEqual(["todo", "chores", "chore", "chore task", "todo task"]);
  });

  it("keeps everything when no aspect is picked", () => {
    expect(filterActivitiesForAspects(ACTIVITIES, [], MAPS)).toBe(ACTIVITIES);
  });

  it("finds the goal an activity works towards", () => {
    expect(goalOf("plan")).toBe("run");
    expect(goalOf("chore task")).toBe("tidy");
    expect(goalOf("habit task")).toBe("sleep");
    expect(goalOf("todo")).toBeNull();
    expect(goalOf("journal task")).toBeNull();
    expect(goalOf("lost task")).toBeNull();
    expect(goalOf("lost plan")).toBeNull();
  });

  it("does without the stacks when they are not loaded", () => {
    const withoutStacks = {
      ...MAPS,
      targetHabitStacksByRefId: undefined,
      targetChoreStacksByRefId: undefined,
    };

    expect(
      names(filterActivitiesForAspects(ACTIVITIES, ["mind"], withoutStacks)),
    ).toEqual([]);
  });
});
