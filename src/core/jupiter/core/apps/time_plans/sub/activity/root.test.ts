/**
 * The scheduling params a time plan activity takes after, and the duration
 * they give a block placed for it.
 */
import type {
  Chore,
  Habit,
  InboxTask,
  TimePlanActivity,
} from "@jupiter/webapi-client";
import {
  BigPlanStatus,
  Difficulty,
  Eisen,
  InboxTaskStatus,
  TimePlanActivityDoneness,
  RecurringTaskPeriod,
  Schedulability,
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  filterActivitiesByTargetStatus,
  filterActivityByFeasabilityWithParents,
  inferDurationMinsForTimePlanActivity,
  inferRequiredDurationMinsForTimePlanActivity,
  isTimePlanActivitySchedulable,
  schedulingParamsForTimePlanActivity,
  sortTimePlanActivitiesBySelectedAttributes,
  sortTimePlanActivitiesNaturally,
  timePlanActivityNameForEvent,
  timePlanActivityTargetNameForEvent,
} from "#/core/apps/time_plans/sub/activity/root";
import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import { aChoreStack } from "#/core/apps/chores/testing/chore";
import { aHabitStack } from "#/core/apps/habits/testing/habit";
import { aTodoTask } from "#/core/apps/todo/testing/todo-task";
import {
  DEFAULT_SCHEDULING_EVENT_COUNT,
  DEFAULT_SCHEDULING_EVENT_DURATION_MINS,
} from "#/core/common/scheduling-params";

const SCHEDULABLE = {
  schedulability: Schedulability.SCHEDULABLE,
  event_duration_mins: DEFAULT_SCHEDULING_EVENT_DURATION_MINS,
  event_count: DEFAULT_SCHEDULING_EVENT_COUNT,
};

const NOT_SCHEDULABLE = {
  schedulability: Schedulability.NOT_SCHEDULABLE,
  event_duration_mins: null,
  event_count: null,
};

function habit(fields: Partial<Habit> = {}): Habit {
  return {
    ref_id: "40",
    name: "A habit",
    stack_ref_id: null,
    gen_params: {
      period: RecurringTaskPeriod.DAILY,
      eisen: Eisen.REGULAR,
      // A hard habit is inferred at 60 minutes.
      difficulty: Difficulty.HARD,
    },
    scheduling_params: SCHEDULABLE,
    ...fields,
  } as Habit;
}

function chore(fields: Partial<Chore> = {}): Chore {
  return {
    ref_id: "50",
    name: "A chore",
    stack_ref_id: "60",
    gen_params: {
      period: RecurringTaskPeriod.DAILY,
      eisen: Eisen.REGULAR,
      difficulty: Difficulty.EASY,
    },
    scheduling_params: SCHEDULABLE,
    ...fields,
  } as Chore;
}

function inboxTask(fields: Partial<InboxTask> = {}): InboxTask {
  return {
    ref_id: "10",
    name: "A task",
    owner: "Habit:std:40",
    status: InboxTaskStatus.NOT_STARTED,
    is_key: false,
    eisen: Eisen.REGULAR,
    // A medium task is inferred at 30 minutes.
    difficulty: Difficulty.MEDIUM,
    ...fields,
  } as InboxTask;
}

function activity(
  target: string,
  fields: Partial<TimePlanActivity> = {},
): TimePlanActivity {
  return {
    ref_id: "900",
    name: "An activity",
    time_plan_ref_id: "5",
    target,
    kind: TimePlanActivityKind.FINISH,
    feasability: TimePlanActivityFeasability.MUST_DO,
    ...fields,
  } as TimePlanActivity;
}

function maps(
  habits: Habit[] = [],
  chores: Chore[] = [],
  tasks: InboxTask[] = [],
) {
  return {
    inboxTasks: new Map(tasks.map((task) => [task.ref_id, task])),
    bigPlans: new Map(),
    habits: new Map(habits.map((h) => [h.ref_id, h])),
    chores: new Map(chores.map((c) => [c.ref_id, c])),
  };
}

describe("isTimePlanActivitySchedulable", () => {
  it("takes after the habit that generated the inbox task", () => {
    const m = maps(
      [habit({ scheduling_params: NOT_SCHEDULABLE })],
      [],
      [inboxTask()],
    );

    expect(
      isTimePlanActivitySchedulable(
        activity("InboxTask:std:10"),
        m.inboxTasks,
        m.bigPlans,
        m.habits,
        m.chores,
      ),
    ).toBe(false);
  });

  it("is true when the entity says nothing about it", () => {
    const m = maps([habit()], [], [inboxTask()]);

    expect(
      isTimePlanActivitySchedulable(
        activity("InboxTask:std:10"),
        m.inboxTasks,
        m.bigPlans,
        m.habits,
        m.chores,
      ),
    ).toBe(true);
  });

  it("lets a stack be scheduled when one of its members can be", () => {
    const m = maps(
      [],
      [
        chore({ ref_id: "50", scheduling_params: NOT_SCHEDULABLE }),
        chore({ ref_id: "51", scheduling_params: SCHEDULABLE }),
      ],
    );

    expect(
      isTimePlanActivitySchedulable(
        activity("ChoreStack:std:60"),
        m.inboxTasks,
        m.bigPlans,
        m.habits,
        m.chores,
      ),
    ).toBe(true);
  });

  it("keeps a stack off the calendar when no member can be scheduled", () => {
    const m = maps(
      [],
      [
        chore({ ref_id: "50", scheduling_params: NOT_SCHEDULABLE }),
        chore({ ref_id: "51", scheduling_params: NOT_SCHEDULABLE }),
      ],
    );

    expect(
      isTimePlanActivitySchedulable(
        activity("ChoreStack:std:60"),
        m.inboxTasks,
        m.bigPlans,
        m.habits,
        m.chores,
      ),
    ).toBe(false);
  });
});

describe("inferDurationMinsForTimePlanActivity", () => {
  it("uses the duration the entity carries", () => {
    const m = maps([habit()], [], [inboxTask()]);

    expect(
      inferDurationMinsForTimePlanActivity(
        activity("InboxTask:std:10"),
        m.inboxTasks,
        m.bigPlans,
        m.habits,
        m.chores,
      ),
    ).toEqual(DEFAULT_SCHEDULING_EVENT_DURATION_MINS);
  });

  it("uses the difficulty when nothing carries scheduling params", () => {
    // The habit that generated the task isn't loaded, so the medium inbox
    // task's own 30 minutes is all there is to go on.
    const m = maps([], [], [inboxTask()]);

    expect(
      inferDurationMinsForTimePlanActivity(
        activity("InboxTask:std:10"),
        m.inboxTasks,
        m.bigPlans,
        m.habits,
        m.chores,
      ),
    ).toEqual(30);
  });

  it("uses the duration hint of whatever generated the task", () => {
    const m = maps(
      [
        habit({
          scheduling_params: {
            schedulability: Schedulability.SCHEDULABLE,
            event_duration_mins: 75,
            event_count: 2,
          },
        }),
      ],
      [],
      [inboxTask()],
    );

    // One block is placed at the hinted length, however many are needed.
    expect(
      inferDurationMinsForTimePlanActivity(
        activity("InboxTask:std:10"),
        m.inboxTasks,
        m.bigPlans,
        m.habits,
        m.chores,
      ),
    ).toEqual(75);
  });
});

describe("inferRequiredDurationMinsForTimePlanActivity", () => {
  it("asks for the whole time all the events need", () => {
    const m = maps(
      [
        habit({
          scheduling_params: {
            schedulability: Schedulability.SCHEDULABLE,
            event_duration_mins: 75,
            event_count: 2,
          },
        }),
      ],
      [],
      [inboxTask()],
    );

    expect(
      inferRequiredDurationMinsForTimePlanActivity(
        activity("InboxTask:std:10"),
        m.inboxTasks,
        m.bigPlans,
        m.habits,
        m.chores,
      ),
    ).toEqual(150);
  });

  it("asks for nothing when it cannot be scheduled", () => {
    const m = maps(
      [habit({ scheduling_params: NOT_SCHEDULABLE })],
      [],
      [inboxTask()],
    );

    expect(
      inferRequiredDurationMinsForTimePlanActivity(
        activity("InboxTask:std:10"),
        m.inboxTasks,
        m.bigPlans,
        m.habits,
        m.chores,
      ),
    ).toEqual(0);
  });
});

describe("timePlanActivityTargetNameForEvent", () => {
  it.each([
    [InboxTaskStatus.DONE, "✅ A task"],
    [InboxTaskStatus.NOT_DONE, "❌ A task"],
    [InboxTaskStatus.IN_PROGRESS, "🚧 A task"],
    [InboxTaskStatus.NOT_STARTED, "A task"],
  ])("marks an inbox task that is %s", (status, name) => {
    expect(timePlanActivityTargetNameForEvent(inboxTask({ status }))).toBe(
      name,
    );
  });

  it.each([
    [BigPlanStatus.DONE, "✅ Move"],
    [BigPlanStatus.NOT_DONE, "❌ Move"],
    [BigPlanStatus.IN_PROGRESS, "🚧 Move"],
    [BigPlanStatus.NOT_STARTED, "Move"],
  ])("marks a big plan that is %s", (status, name) => {
    expect(
      timePlanActivityTargetNameForEvent(
        null,
        aBigPlan("3", "Move", { status }),
      ),
    ).toBe(name);
  });

  it.each([false, true])("marks each other target archived, %s", (archived) => {
    const mark = archived ? "❌ " : "";
    const todo = aTodoTask("4", { name: "Report" as never, archived });
    const run = habit({ name: "Run" as never, archived });
    const dishes = chore({ name: "Dishes" as never, archived });
    const morning = aHabitStack("8", "Morning", undefined, { archived });
    const tidy = aChoreStack("9", "Tidy", undefined, { archived });

    expect([
      timePlanActivityTargetNameForEvent(null, null, "1", todo),
      timePlanActivityTargetNameForEvent(null, null, "1", null, run),
      timePlanActivityTargetNameForEvent(null, null, "1", null, null, dishes),
      timePlanActivityTargetNameForEvent(
        null,
        null,
        "1",
        null,
        null,
        null,
        morning,
      ),
      timePlanActivityTargetNameForEvent(
        null,
        null,
        "1",
        null,
        null,
        null,
        null,
        tidy,
      ),
    ]).toEqual(
      ["Report", "Run", "Dishes", "Morning", "Tidy"].map(
        (name) => `${mark}${name}`,
      ),
    );
  });

  it("names the activity when its target isn't loaded", () => {
    expect(timePlanActivityTargetNameForEvent(null, null, "22")).toBe(
      "📋 Work on activity 22",
    );
    expect(timePlanActivityTargetNameForEvent()).toBe(
      "📋 Work on activity unknown",
    );
  });

  it("names an entry by its target", () => {
    expect(
      timePlanActivityNameForEvent({
        time_plan_activity: activity("InboxTask:std:10"),
        target_inbox_task: inboxTask(),
      } as never),
    ).toBe("A task");
  });
});

describe("filterActivityByFeasabilityWithParents", () => {
  const stretch = TimePlanActivityFeasability.STRETCH;
  const mustDo = TimePlanActivityFeasability.MUST_DO;
  const ofHabit = activity("InboxTask:std:10", { ref_id: "1" });
  const parent = activity("Habit:std:40", {
    ref_id: "2",
    feasability: stretch,
  });

  it("goes by the activity's own feasability for what isn't an inbox task", () => {
    expect(
      filterActivityByFeasabilityWithParents(
        [parent],
        new Map(),
        new Map(),
        stretch,
      ),
    ).toEqual([parent]);
  });

  it("goes by the parent's for an inbox task of something in the plan", () => {
    expect(
      filterActivityByFeasabilityWithParents(
        [ofHabit],
        new Map([["Habit:std:40", parent]]),
        maps([], [], [inboxTask()]).inboxTasks,
        stretch,
      ),
    ).toEqual([ofHabit]);
  });

  it.each([
    ["not loaded", [], new Map()],
    [
      "of no habit, chore or big plan",
      [inboxTask({ owner: "TodoTask:std:4" as never })],
      new Map(),
    ],
    ["of something not in the plan", [inboxTask()], new Map()],
  ])("goes by the activity's own for an inbox task %s", (_, tasks, parents) => {
    expect(
      filterActivityByFeasabilityWithParents(
        [ofHabit],
        parents as Map<string, TimePlanActivity>,
        maps([], [], tasks as InboxTask[]).inboxTasks,
        mustDo,
      ),
    ).toEqual([ofHabit]);
  });
});

describe("filterActivitiesByTargetStatus", () => {
  const targets = [
    "InboxTask:std:10",
    "TodoTask:std:4",
    "Habit:std:40",
    "HabitStack:std:8",
    "ChoreStack:std:9",
    "Chore:std:50",
    "BigPlan:std:3",
  ];
  const activities = targets.map((target, index) =>
    activity(target, { ref_id: `${index}` }),
  );

  function kept(
    fields: { archived?: boolean; suspended?: boolean },
    withMaps: boolean,
    doneness: Record<string, TimePlanActivityDoneness> = {},
  ): string[] {
    const tasks = withMaps
      ? []
      : [
          inboxTask({
            ref_id: "11",
            owner: "TodoTask:std:4" as never,
            ...fields,
          }),
          inboxTask({
            ref_id: "12",
            owner: "Habit:std:40" as never,
            ...fields,
          }),
          inboxTask({
            ref_id: "13",
            owner: "Chore:std:50" as never,
            ...fields,
          }),
        ];
    return filterActivitiesByTargetStatus(
      activities,
      maps([], [], [inboxTask(fields), ...tasks]).inboxTasks,
      new Map([["3", aBigPlan("3", "Move", fields)]]),
      doneness,
      withMaps ? new Map([["4", aTodoTask("4", fields)]]) : undefined,
      withMaps ? new Map([["40", habit(fields)]]) : undefined,
      withMaps ? new Map([["50", chore(fields)]]) : undefined,
      withMaps
        ? new Map([["8", aHabitStack("8", "Morning", undefined, fields)]])
        : undefined,
      withMaps
        ? new Map([["9", aChoreStack("9", "Tidy", undefined, fields)]])
        : undefined,
    ).map((it) => it.target);
  }

  it("keeps what is live", () => {
    expect(kept({}, true)).toEqual(targets);
  });

  it("drops what is archived", () => {
    expect(kept({ archived: true }, true)).toEqual([]);
  });

  it("drops suspended habits and chores", () => {
    expect(kept({ suspended: true }, true)).toEqual(
      targets.filter(
        (it) => !it.startsWith("Habit:") && !it.startsWith("Chore:"),
      ),
    );
  });

  it("drops what is done", () => {
    expect(kept({}, true, { "0": TimePlanActivityDoneness.DONE })).toEqual(
      targets.slice(1),
    );
  });

  it("goes by the tasks of todos, habits and chores it hasn't loaded", () => {
    expect(kept({ archived: true }, false)).toEqual([
      "HabitStack:std:8",
      "ChoreStack:std:9",
    ]);
    expect(kept({}, false)).toEqual(targets);
  });

  it("keeps what it has nothing of", () => {
    expect(
      filterActivitiesByTargetStatus(activities, new Map(), new Map(), {}).map(
        (it) => it.target,
      ),
    ).toEqual(targets);
  });

  it("refuses a target of no kind it knows", () => {
    expect(() =>
      filterActivitiesByTargetStatus(
        [activity("Vision:std:1")],
        new Map(),
        new Map(),
        {},
      ),
    ).toThrow("This should not happen");
  });
});

describe("sortTimePlanActivitiesNaturally", () => {
  it("groups the tasks under what made them, after what has a group", () => {
    const tasks = maps(
      [],
      [],
      [
        inboxTask({ ref_id: "10", owner: "Habit:std:40" as never }),
        inboxTask({ ref_id: "11", owner: "TodoTask:std:4" as never }),
      ],
    ).inboxTasks;
    const loose = activity("InboxTask:std:11", { ref_id: "1" });
    const unknown = activity("InboxTask:std:12", { ref_id: "2" });
    const ofHabit = activity("InboxTask:std:10", { ref_id: "3" });
    const theHabit = activity("Habit:std:40", { ref_id: "4" });
    const bigPlan = activity("BigPlan:std:3", { ref_id: "5" });

    expect(
      sortTimePlanActivitiesNaturally(
        [loose, ofHabit, unknown, theHabit, bigPlan],
        tasks,
      ).map((it) => it.ref_id),
    ).toEqual(["5", "4", "3", "1", "2"]);
  });

  it("puts the archived last, then by feasability and kind", () => {
    const first = activity("BigPlan:std:3", { ref_id: "1" });
    const archived = activity("BigPlan:std:3", { ref_id: "2", archived: true });
    const stretch = activity("BigPlan:std:3", {
      ref_id: "3",
      feasability: TimePlanActivityFeasability.STRETCH,
    });

    expect(
      sortTimePlanActivitiesNaturally(
        [archived, stretch, first],
        new Map(),
      ).map((it) => it.ref_id),
    ).toEqual(["1", "3", "2"]);
    expect(
      sortTimePlanActivitiesNaturally([first, archived], new Map()).map(
        (it) => it.ref_id,
      ),
    ).toEqual(["1", "2"]);
  });

  it("puts finishing before making progress, all else the same", () => {
    const finish = activity("BigPlan:std:3", { ref_id: "1" });
    const progress = activity("BigPlan:std:3", {
      ref_id: "2",
      kind: TimePlanActivityKind.MAKE_PROGRESS,
    });

    expect(
      sortTimePlanActivitiesNaturally([progress, finish], new Map()).map(
        (it) => it.ref_id,
      ),
    ).toEqual(["1", "2"]);
  });

  it("puts what matches the kind and feasability picked first", () => {
    const finish = activity("BigPlan:std:3", { ref_id: "1" });
    const progress = activity("BigPlan:std:3", {
      ref_id: "2",
      kind: TimePlanActivityKind.MAKE_PROGRESS,
      feasability: TimePlanActivityFeasability.STRETCH,
    });

    expect(
      sortTimePlanActivitiesBySelectedAttributes(
        [finish, progress],
        new Map(),
        TimePlanActivityKind.MAKE_PROGRESS,
        TimePlanActivityFeasability.STRETCH,
      ).map((it) => it.ref_id),
    ).toEqual(["2", "1"]);
  });
});

describe("schedulingParamsForTimePlanActivity", () => {
  const bigPlans = new Map([
    ["3", aBigPlan("3", "Move", { scheduling_params: SCHEDULABLE })],
  ]);
  const todos = new Map([
    ["4", aTodoTask("4", { scheduling_params: SCHEDULABLE })],
  ]);

  it.each([
    ["Habit:std:40"],
    ["Chore:std:50"],
    ["BigPlan:std:3"],
    ["TodoTask:std:4"],
  ])("takes an inbox task's from the %s that made it", (owner) => {
    const { inboxTasks, habits, chores } = maps(
      [habit()],
      [chore()],
      [inboxTask({ owner: owner as never })],
    );

    expect(
      schedulingParamsForTimePlanActivity(
        activity("InboxTask:std:10"),
        inboxTasks,
        bigPlans,
        habits,
        chores,
        todos,
      ),
    ).toEqual(SCHEDULABLE);
  });

  it("has none for a task of what carries none, or of what isn't loaded", () => {
    const { habits, chores } = maps();
    for (const owner of [
      "Metric:std:1",
      "TodoTask:std:4",
      "Chore:std:50",
      "BigPlan:std:3",
    ]) {
      expect(
        schedulingParamsForTimePlanActivity(
          activity("InboxTask:std:10"),
          maps([], [], [inboxTask({ owner: owner as never })]).inboxTasks,
          new Map(),
          habits,
          chores,
        ),
      ).toBeNull();
    }
  });

  it.each([["TodoTask:std:4"], ["BigPlan:std:3"]])(
    "takes the %s's own",
    (target) => {
      const { inboxTasks, habits, chores } = maps();
      expect(
        schedulingParamsForTimePlanActivity(
          activity(target),
          inboxTasks,
          bigPlans,
          habits,
          chores,
          todos,
        ),
      ).toEqual(SCHEDULABLE);
      expect(
        schedulingParamsForTimePlanActivity(
          activity(target),
          inboxTasks,
          new Map(),
          habits,
          chores,
        ),
      ).toBeNull();
    },
  );

  it("has none for a target of no kind it knows", () => {
    const { inboxTasks, habits, chores } = maps();
    expect(
      schedulingParamsForTimePlanActivity(
        activity("Vision:std:1"),
        inboxTasks,
        new Map(),
        habits,
        chores,
      ),
    ).toBeNull();
  });
});

describe("inferDurationMinsForTimePlanActivity, from difficulty", () => {
  function minsOf(
    target: string,
    {
      habits = [],
      chores = [],
      tasks = [],
      habitStacks,
      choreStacks,
    }: {
      habits?: Habit[];
      chores?: Chore[];
      tasks?: InboxTask[];
      habitStacks?: Map<string, never>;
      choreStacks?: Map<string, never>;
    } = {},
  ): number {
    const all = maps(
      habits.map((it) => ({ ...it, scheduling_params: NOT_SCHEDULABLE })),
      chores.map((it) => ({ ...it, scheduling_params: NOT_SCHEDULABLE })),
      tasks,
    );
    return inferDurationMinsForTimePlanActivity(
      activity(target),
      all.inboxTasks,
      new Map([["3", aBigPlan("3", "Move", { difficulty: Difficulty.EASY })]]),
      all.habits,
      all.chores,
      habitStacks,
      choreStacks,
    );
  }

  it("sums a stack's members", () => {
    expect(
      minsOf("HabitStack:std:8", {
        habits: [
          habit({ ref_id: "40", stack_ref_id: "8" }),
          habit({ ref_id: "41", stack_ref_id: "8" }),
        ],
      }),
    ).toBe(120);
    expect(
      minsOf("ChoreStack:std:60", {
        chores: [chore(), chore({ ref_id: "51" })],
      }),
    ).toBe(minsOf("Chore:std:50", { chores: [chore()] }) * 2);
  });

  it("takes a stack with no members it knows of as hard", () => {
    expect(
      minsOf("HabitStack:std:8", {
        habitStacks: new Map([["8", {} as never]]),
      }),
    ).toBe(60);
    expect(
      minsOf("ChoreStack:std:9", {
        choreStacks: new Map([["9", {} as never]]),
      }),
    ).toBe(60);
  });

  it("goes by a chore's task, or the chore", () => {
    expect(
      minsOf("Chore:std:50", {
        tasks: [inboxTask({ owner: "Chore:std:50" as never })],
      }),
    ).toBe(30);
    expect(minsOf("Chore:std:50", { chores: [chore()] })).toBeLessThan(60);
  });

  it("goes by a todo's task, and a big plan's difficulty", () => {
    expect(
      minsOf("TodoTask:std:4", {
        tasks: [inboxTask({ owner: "TodoTask:std:4" as never })],
      }),
    ).toBe(30);
    expect(minsOf("BigPlan:std:3")).toBeLessThan(60);
  });

  it("goes by a habit's task, or the habit", () => {
    expect(minsOf("Habit:std:40", { tasks: [inboxTask()] })).toBe(30);
    expect(
      minsOf("Habit:std:40", {
        habits: [
          habit({
            gen_params: { ...habit().gen_params, difficulty: Difficulty.EASY },
          }),
        ],
      }),
    ).toBeLessThan(60);
  });

  it("leaves out what isn't in the stack", () => {
    expect(
      minsOf("HabitStack:std:8", {
        habits: [
          habit({ ref_id: "40", stack_ref_id: "8" }),
          habit({ ref_id: "41" }),
        ],
      }),
    ).toBe(60);
    expect(
      minsOf("ChoreStack:std:60", {
        chores: [chore(), chore({ ref_id: "51", stack_ref_id: null })],
      }),
    ).toBe(minsOf("Chore:std:50", { chores: [chore()] }));
  });

  it("takes what it knows nothing of as hard", () => {
    expect(minsOf("Vision:std:1")).toBe(60);
    for (const target of [
      "InboxTask:std:10",
      "TodoTask:std:4",
      "Habit:std:40",
      "HabitStack:std:8",
      "ChoreStack:std:9",
      "Chore:std:50",
      "BigPlan:std:4",
    ]) {
      expect(minsOf(target)).toBe(60);
    }
  });
});
