import type {
  ADate,
  Chore,
  EntityLink,
  Habit,
  InboxTask,
  TimeEventInDayBlock,
} from "@jupiter/webapi-client";
import { InboxTaskStatus } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  choreActivitiesByStackTarget,
  choreActivitiesForStackMembers,
  habitActivitiesByStackTarget,
  habitActivitiesForStackMembers,
  habitAndChoreChildActivitiesByParentTarget,
  habitChoreInboxTaskStats,
  habitOrChoreParentTargetForInboxTaskActivity,
  selectHabitOrChorePlaceActivity,
  selectStackPlaceActivities,
  stackParentTargetForChoreActivity,
  stackParentTargetForHabitActivity,
  timeEventCountForTimePlanActivity,
} from "#/core/apps/time_plans/sub/activity/habit-chore-group";
import { parentActivitiesByTargetRefId } from "#/core/apps/time_plans/sub/activity/group-by-parent";
import { anActivity } from "#/core/apps/time_plans/testing/activity";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";

function byRefId<T extends { ref_id: string }>(...items: T[]): Map<string, T> {
  return new Map(items.map((item) => [item.ref_id, item]));
}

function task(
  refId: string,
  owner: string,
  overrides: Partial<InboxTask> = {},
): InboxTask {
  return anInboxTask(refId, { owner: owner as EntityLink, ...overrides });
}

function events(count: number): TimeEventInDayBlock[] {
  return Array.from({ length: count }, () => ({}) as TimeEventInDayBlock);
}

function names(activities: { ref_id: string }[] | undefined): string[] {
  return (activities ?? []).map((activity) => activity.ref_id);
}

describe("an inbox task's habit or chore", () => {
  const tasks = byRefId(
    task("1", "Habit:std:7"),
    task("2", "Chore:std:8"),
    task("3", "BigPlan:std:9"),
  );

  it("is the owner of the task, if a habit or a chore", () => {
    const parentOf = (target: string) =>
      habitOrChoreParentTargetForInboxTaskActivity(
        anActivity("a", target),
        tasks,
      );

    expect(parentOf("InboxTask:std:1")).toBe("Habit:std:7");
    expect(parentOf("InboxTask:std:2")).toBe("Chore:std:8");
    expect(parentOf("InboxTask:std:3")).toBeUndefined();
    expect(parentOf("InboxTask:std:404")).toBeUndefined();
    expect(parentOf("Habit:std:7")).toBeUndefined();
  });

  it("groups the task activities under the habits and chores on the plan, earliest first", () => {
    const withDates = byRefId(
      task("1", "Habit:std:7", { due_date: "2026-06-20" as ADate }),
      task("2", "Habit:std:7", { due_date: "2026-06-16" as ADate }),
      task("9", "Habit:std:7"),
      task("10", "Habit:std:7"),
      task("4", "Chore:std:8"),
    );
    const activities = [
      anActivity("habit", "Habit:std:7"),
      anActivity("t1", "InboxTask:std:1"),
      anActivity("t2", "InboxTask:std:2"),
      anActivity("t10", "InboxTask:std:10"),
      anActivity("t9", "InboxTask:std:9"),
      anActivity("t4", "InboxTask:std:4"),
    ];

    const children = habitAndChoreChildActivitiesByParentTarget(
      activities,
      withDates,
      parentActivitiesByTargetRefId(activities),
    );

    expect([...children.keys()]).toEqual(["Habit:std:7"]);
    expect(names(children.get("Habit:std:7"))).toEqual([
      "t2",
      "t1",
      "t9",
      "t10",
    ]);
  });
});

describe("habits and chores in a stack", () => {
  const habits = byRefId(
    { ref_id: "1", stack_ref_id: "5" } as Habit,
    { ref_id: "2", stack_ref_id: null } as Habit,
    { ref_id: "3", stack_ref_id: "6" } as Habit,
  );
  const chores = byRefId(
    { ref_id: "1", stack_ref_id: "5" } as Chore,
    { ref_id: "2" } as Chore,
  );

  it("finds the stack of a habit or a chore", () => {
    expect(
      stackParentTargetForHabitActivity(anActivity("a", "Habit:std:1"), habits),
    ).toBe("HabitStack:std:5");
    expect(
      stackParentTargetForHabitActivity(anActivity("a", "Habit:std:2"), habits),
    ).toBeUndefined();
    expect(
      stackParentTargetForHabitActivity(anActivity("a", "Chore:std:1"), habits),
    ).toBeUndefined();
    expect(
      stackParentTargetForChoreActivity(anActivity("a", "Chore:std:1"), chores),
    ).toBe("ChoreStack:std:5");
    expect(
      stackParentTargetForChoreActivity(anActivity("a", "Chore:std:2"), chores),
    ).toBeUndefined();
    expect(
      stackParentTargetForChoreActivity(anActivity("a", "Habit:std:1"), chores),
    ).toBeUndefined();
  });

  it("groups habit and chore activities under the stacks on the plan", () => {
    const activities = [
      anActivity("stack", "HabitStack:std:5"),
      anActivity("chore stack", "ChoreStack:std:5"),
      anActivity("h1", "Habit:std:1"),
      anActivity("h2", "Habit:std:2"),
      anActivity("h3", "Habit:std:3"),
      anActivity("c1", "Chore:std:1"),
      anActivity("c2", "Chore:std:2"),
    ];
    const parents = parentActivitiesByTargetRefId(activities);

    expect(
      Object.fromEntries(
        [...habitActivitiesByStackTarget(activities, habits, parents)].map(
          ([key, value]) => [key, names(value)],
        ),
      ),
    ).toEqual({ "HabitStack:std:5": ["h1"] });
    expect(
      Object.fromEntries(
        [...choreActivitiesByStackTarget(activities, chores, parents)].map(
          ([key, value]) => [key, names(value)],
        ),
      ),
    ).toEqual({ "ChoreStack:std:5": ["c1"] });
  });

  it("finds the live activities of a stack's members, in the members' order", () => {
    const activities = [
      anActivity("h1", "Habit:std:1"),
      anActivity("h2", "Habit:std:2", { archived: true }),
      anActivity("h3", "Habit:std:3"),
      anActivity("c1", "Chore:std:1"),
    ];

    expect(
      names(
        habitActivitiesForStackMembers(activities, [
          { ref_id: "3" } as Habit,
          { ref_id: "2" } as Habit,
          { ref_id: "1" } as Habit,
          { ref_id: "4" } as Habit,
        ]),
      ),
    ).toEqual(["h3", "h1"]);
    expect(
      names(
        choreActivitiesForStackMembers(activities, [
          { ref_id: "1" } as Chore,
          { ref_id: "2" } as Chore,
        ]),
      ),
    ).toEqual(["c1"]);
  });
});

describe("placing a habit or chore on the calendar", () => {
  const tasks = byRefId(
    task("1", "Habit:std:7"),
    task("2", "Habit:std:7"),
    task("3", "Habit:std:7", { status: InboxTaskStatus.DONE }),
    task("4", "Habit:std:7", { status: InboxTaskStatus.NOT_DONE }),
  );
  const t1 = anActivity("t1", "InboxTask:std:1");
  const t2 = anActivity("t2", "InboxTask:std:2");
  const t3 = anActivity("t3", "InboxTask:std:3");
  const t4 = anActivity("t4", "InboxTask:std:4");

  it("counts the events of the activity and of its inbox task", () => {
    const timeEvents = new Map([
      ["tpa:t1", events(1)],
      ["it:1", events(2)],
      ["tpa:habit", events(3)],
    ]);

    expect(timeEventCountForTimePlanActivity(t1, tasks, timeEvents)).toBe(3);
    expect(timeEventCountForTimePlanActivity(t2, tasks, timeEvents)).toBe(0);
    expect(
      timeEventCountForTimePlanActivity(
        anActivity("habit", "Habit:std:7"),
        tasks,
        timeEvents,
      ),
    ).toBe(3);
    expect(
      timeEventCountForTimePlanActivity(
        anActivity("lost", "InboxTask:std:404"),
        tasks,
        timeEvents,
      ),
    ).toBe(0);
  });

  it("fills the unfinished task with the fewest events first", () => {
    const timeEvents = new Map([["it:1", events(1)]]);

    expect(
      selectHabitOrChorePlaceActivity([t1, t2, t3], tasks, timeEvents)?.ref_id,
    ).toBe("t2");
    expect(
      selectHabitOrChorePlaceActivity([t1, t2], tasks, new Map())?.ref_id,
    ).toBe("t1");
  });

  it("still places on a finished task when they are all finished", () => {
    expect(
      selectHabitOrChorePlaceActivity(
        [t3, t4],
        tasks,
        new Map([["it:3", events(1)]]),
      )?.ref_id,
    ).toBe("t4");
  });

  it("places nowhere when every task activity is archived", () => {
    expect(
      selectHabitOrChorePlaceActivity(
        [anActivity("t1", "InboxTask:std:1", { archived: true })],
        tasks,
        new Map(),
      ),
    ).toBeUndefined();
  });

  it("places a stack's habits on their tasks, or on the habit itself", () => {
    const habitWithTasks = anActivity("h7", "Habit:std:7");
    const habitAlone = anActivity("h8", "Habit:std:8");
    const archived = anActivity("h9", "Habit:std:9", { archived: true });

    expect(
      names(
        selectStackPlaceActivities(
          [habitWithTasks, habitAlone, archived],
          tasks,
          new Map(),
          new Map([["Habit:std:7", [t1, t2]]]),
        ),
      ),
    ).toEqual(["t1", "h8"]);
  });

  it("counts the tasks that are done, not done, and not started yet", () => {
    expect(
      habitChoreInboxTaskStats(
        [t1, t2, t3, t4, anActivity("habit", "Habit:std:7")],
        tasks,
      ),
    ).toEqual({ notStartedCount: 2, doneCount: 1, notDoneCount: 1 });
  });
});
