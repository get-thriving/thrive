import type {
  BigPlan,
  BigPlanStats,
  Chore,
  ChoreStack,
  Habit,
  HabitStack,
  InboxTask,
  TimeEventInDayBlock,
  TimePlanActivity,
  TodoTask,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  snapshotFromTimePlanActivityLoad,
  snapshotFromTimePlanLoad,
} from "#/core/apps/time_plans/store/snapshots";

function a<T>(refId: string): T {
  return { ref_id: refId } as T;
}

function refIds(
  items: ReadonlyArray<{ ref_id?: string }>,
): (string | undefined)[] {
  return items.map((item) => item.ref_id);
}

const ACTIVITY = a<TimePlanActivity>("act");

describe("snapshotFromTimePlanLoad", () => {
  it("puts the targets and the completed non-targets together", () => {
    const snapshot = snapshotFromTimePlanLoad({
      activities: [ACTIVITY],
      targetInboxTasks: [a<InboxTask>("it1")],
      completedNontargetInboxTasks: [a<InboxTask>("it2")],
      targetBigPlans: [a<BigPlan>("bp1")],
      completedNontargetBigPlans: [a<BigPlan>("bp2")],
      bigPlanStats: [{ big_plan_ref_id: "bp1" } as BigPlanStats],
      targetTodoTasks: [a<TodoTask>("td")],
      targetHabits: [a<Habit>("h")],
      targetHabitStacks: [a<HabitStack>("hs")],
      targetChores: [a<Chore>("c")],
      targetChoreStacks: [a<ChoreStack>("cs")],
      activityTimeEventBlocks: [a<TimeEventInDayBlock>("te")],
    });

    expect(refIds(snapshot.inboxTasks ?? [])).toEqual(["it1", "it2"]);
    expect(refIds(snapshot.bigPlans ?? [])).toEqual(["bp1", "bp2"]);
    expect(snapshot.bigPlanStats).toHaveLength(1);
    expect(refIds(snapshot.todoTasks ?? [])).toEqual(["td"]);
    expect(refIds(snapshot.habits ?? [])).toEqual(["h"]);
    expect(refIds(snapshot.habitStacks ?? [])).toEqual(["hs"]);
    expect(refIds(snapshot.chores ?? [])).toEqual(["c"]);
    expect(refIds(snapshot.choreStacks ?? [])).toEqual(["cs"]);
    expect(refIds(snapshot.timeEventBlocks ?? [])).toEqual(["te"]);
  });

  it("is empty but for the activities when the rest did not load", () => {
    expect(
      snapshotFromTimePlanLoad({ activities: [ACTIVITY], targetHabits: null }),
    ).toEqual({
      activities: [ACTIVITY],
      inboxTasks: [],
      bigPlans: [],
      bigPlanStats: [],
      todoTasks: [],
      habits: [],
      habitStacks: [],
      chores: [],
      choreStacks: [],
      timeEventBlocks: [],
    });
  });
});

describe("snapshotFromTimePlanActivityLoad", () => {
  it("gathers the target and everything that came along with it", () => {
    const snapshot = snapshotFromTimePlanActivityLoad({
      timePlanActivity: ACTIVITY,
      targetInboxTask: a<InboxTask>("it-target"),
      targetTodoTaskInfo: { inbox_task: a<InboxTask>("it-todo") },
      targetBigPlan: a<BigPlan>("bp"),
      targetBigPlanInfo: {
        inbox_tasks: [a<InboxTask>("it-plan")],
        stats: { big_plan_ref_id: "bp" } as BigPlanStats,
      },
      targetTodoTask: a<TodoTask>("td"),
      targetHabit: a<Habit>("h"),
      targetHabitInfo: {
        inbox_tasks: [a<InboxTask>("it-habit")],
        stack: a<HabitStack>("hs-of-h"),
      },
      targetHabitStack: a<HabitStack>("hs"),
      targetHabitStackInfo: { habits: [a<Habit>("h-in-hs")] },
      targetChore: a<Chore>("c"),
      targetChoreInfo: {
        inbox_tasks: [a<InboxTask>("it-chore")],
        stack: a<ChoreStack>("cs-of-c"),
      },
      targetChoreStack: a<ChoreStack>("cs"),
      targetChoreStackInfo: { chores: [a<Chore>("c-in-cs")] },
      stackInboxTasks: [a<InboxTask>("it-hs")],
      choreStackInboxTasks: [a<InboxTask>("it-cs")],
      allHabits: [a<Habit>("h-all")],
      allStacks: [a<HabitStack>("hs-all")],
      allChores: [a<Chore>("c-all")],
      allChoreStacks: [a<ChoreStack>("cs-all")],
      activityTimeEventBlocks: [a<TimeEventInDayBlock>("te")],
    });

    expect(snapshot.activities).toEqual([ACTIVITY]);
    expect(refIds(snapshot.inboxTasks ?? [])).toEqual([
      "it-target",
      "it-todo",
      "it-plan",
      "it-habit",
      "it-chore",
      "it-hs",
      "it-cs",
    ]);
    expect(refIds(snapshot.bigPlans ?? [])).toEqual(["bp"]);
    expect(snapshot.bigPlanStats).toHaveLength(1);
    expect(refIds(snapshot.todoTasks ?? [])).toEqual(["td"]);
    expect(refIds(snapshot.habits ?? [])).toEqual(["h", "h-in-hs", "h-all"]);
    expect(refIds(snapshot.habitStacks ?? [])).toEqual([
      "hs",
      "hs-of-h",
      "hs-all",
    ]);
    expect(refIds(snapshot.chores ?? [])).toEqual(["c", "c-in-cs", "c-all"]);
    expect(refIds(snapshot.choreStacks ?? [])).toEqual([
      "cs",
      "cs-of-c",
      "cs-all",
    ]);
    expect(refIds(snapshot.timeEventBlocks ?? [])).toEqual(["te"]);
  });

  it("has only the activity when nothing else came", () => {
    const snapshot = snapshotFromTimePlanActivityLoad({
      timePlanActivity: ACTIVITY,
      targetHabitInfo: null,
    });

    expect(snapshot.activities).toEqual([ACTIVITY]);
    expect(snapshot.inboxTasks).toEqual([]);
    expect(snapshot.habitStacks).toEqual([]);
    expect(snapshot.bigPlanStats).toEqual([]);
  });
});
