import type {
  ADate,
  Chore,
  ChoreStack,
  Habit,
  HabitStack,
  InboxTaskFindResultEntry,
} from "@jupiter/webapi-client";
import {
  Difficulty,
  Eisen,
  InboxTaskStatus,
  RecurringTaskPeriod,
} from "@jupiter/webapi-client";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import {
  HABIT,
  TODO_TASK,
  BIG_PLAN,
  CHORE,
  SLACK_TASK,
  EMAIL_TASK,
  METRIC,
} from "#/core/common/sub/inbox_tasks/parent-link-namespace";
import {
  doesInboxTaskAllowChangingBigPlan,
  excludeInboxTasksAlreadyShown,
  filterInboxTasksForDisplay,
  inboxTaskFindEntryToParent,
  inferDurationMinsFromInboxTask,
  isInboxTaskCoreFieldEditable,
  OCCASION_TASK_DIFFICULTY,
  sortInboxTasksByEisenAndDifficulty,
  sortInboxTasksByHabitStackThenEisenAndDifficulty,
  sortInboxTasksNaturally,
  WORKING_MEM_CLEANUP_TASK_DIFFICULTY,
} from "#/core/common/sub/inbox_tasks/root";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";

function refIds(tasks: { ref_id: string }[]): string[] {
  return tasks.map((task) => task.ref_id);
}

const ALL_DATED = {
  includeIfNoActionableDate: true,
  includeIfNoDueDate: true,
};

describe("inbox tasks", () => {
  it("gives generated tasks with no difficulty of their own an easy one", () => {
    expect(OCCASION_TASK_DIFFICULTY).toBe(Difficulty.EASY);
    expect(WORKING_MEM_CLEANUP_TASK_DIFFICULTY).toBe(Difficulty.EASY);
  });

  it("reads the parents of a task from what find returns", () => {
    const habit = { ref_id: "3" } as Habit;
    const entry = {
      inbox_task: anInboxTask("1"),
      habit,
      big_plan: null,
    } as InboxTaskFindResultEntry;

    const parent = inboxTaskFindEntryToParent(entry);

    expect(parent.habit).toBe(habit);
    expect(parent.bigPlan).toBeUndefined();
    expect(parent.owner).toBeUndefined();
  });
});

describe("filterInboxTasksForDisplay", () => {
  it("leaves out archived tasks unless asked for them", () => {
    const tasks = [anInboxTask("1"), anInboxTask("2", { archived: true })];

    expect(
      refIds(filterInboxTasksForDisplay(tasks, {}, {}, ALL_DATED)),
    ).toEqual(["1"]);
    expect(
      refIds(
        filterInboxTasksForDisplay(
          tasks,
          {},
          {},
          {
            ...ALL_DATED,
            allowArchived: true,
          },
        ),
      ),
    ).toEqual(["1", "2"]);
  });

  it("keeps the sources asked for", () => {
    const tasks = [anInboxTask("1"), anInboxTask("2", { owner: `${HABIT}:9` })];

    expect(
      refIds(
        filterInboxTasksForDisplay(
          tasks,
          {},
          {},
          {
            ...ALL_DATED,
            allowSources: [HABIT],
          },
        ),
      ),
    ).toEqual(["2"]);
  });

  it("goes by the status and eisen the user just picked, before the server says", () => {
    const tasks = [
      anInboxTask("1"),
      anInboxTask("2", { status: InboxTaskStatus.DONE, eisen: Eisen.URGENT }),
    ];
    const optimistic = {
      "1": { status: InboxTaskStatus.DONE, eisen: Eisen.URGENT },
      "2": { status: InboxTaskStatus.NOT_STARTED },
    };

    expect(
      refIds(
        filterInboxTasksForDisplay(tasks, {}, optimistic, {
          ...ALL_DATED,
          allowStatuses: [InboxTaskStatus.DONE],
        }),
      ),
    ).toEqual(["1"]);
    expect(
      refIds(
        filterInboxTasksForDisplay(tasks, {}, optimistic, {
          ...ALL_DATED,
          allowEisens: [Eisen.URGENT],
        }),
      ),
    ).toEqual(["1", "2"]);
    expect(
      refIds(
        filterInboxTasksForDisplay(
          tasks,
          {},
          {},
          {
            ...ALL_DATED,
            allowEisens: [Eisen.REGULAR],
            allowStatuses: [InboxTaskStatus.NOT_STARTED],
          },
        ),
      ),
    ).toEqual(["1"]);
  });

  it("keeps the difficulties asked for", () => {
    const tasks = [
      anInboxTask("1"),
      anInboxTask("2", { difficulty: Difficulty.HARD }),
    ];

    expect(
      refIds(
        filterInboxTasksForDisplay(
          tasks,
          {},
          {},
          {
            ...ALL_DATED,
            allowDifficulties: [Difficulty.HARD],
          },
        ),
      ),
    ).toEqual(["2"]);
  });

  it("keeps the tasks whose dates fall in the range", () => {
    const tasks = [
      anInboxTask("none"),
      anInboxTask("early", {
        actionable_date: "2026-06-01" as ADate,
        due_date: "2026-06-02" as ADate,
      }),
      anInboxTask("in", {
        actionable_date: "2026-06-10" as ADate,
        due_date: "2026-06-12" as ADate,
      }),
      anInboxTask("late", {
        actionable_date: "2026-06-20" as ADate,
        due_date: "2026-06-30" as ADate,
      }),
    ];
    const start = DateTime.fromISO("2026-06-05");
    const end = DateTime.fromISO("2026-06-15");

    expect(
      refIds(
        filterInboxTasksForDisplay(
          tasks,
          {},
          {},
          {
            ...ALL_DATED,
            actionableDateStart: start,
            actionableDateEnd: end,
          },
        ),
      ),
    ).toEqual(["none", "in"]);
    expect(
      refIds(
        filterInboxTasksForDisplay(
          tasks,
          {},
          {},
          {
            ...ALL_DATED,
            dueDateStart: start,
            dueDateEnd: end,
          },
        ),
      ),
    ).toEqual(["none", "in"]);
    expect(
      refIds(
        filterInboxTasksForDisplay(
          tasks,
          {},
          {},
          {
            includeIfNoDueDate: true,
          },
        ),
      ),
    ).toEqual(["early", "in", "late"]);
    expect(
      refIds(
        filterInboxTasksForDisplay(
          tasks,
          {},
          {},
          {
            includeIfNoActionableDate: true,
          },
        ),
      ),
    ).toEqual(["early", "in", "late"]);
  });

  it("leaves the tasks of no habit or chore to the other filters", () => {
    const tasks = [anInboxTask("1"), anInboxTask("2")];
    const parents = {
      "2": {
        habit: { gen_params: { period: RecurringTaskPeriod.WEEKLY } } as Habit,
      },
    };

    expect(
      refIds(
        filterInboxTasksForDisplay(
          tasks,
          parents,
          {},
          {
            ...ALL_DATED,
            allowPeriodsIfHabit: [RecurringTaskPeriod.DAILY],
            allowPeriodsIfChore: [RecurringTaskPeriod.DAILY],
          },
        ),
      ),
    ).toEqual(["1"]);
  });

  it("keeps habit and chore tasks of the periods asked for", () => {
    const tasks = [anInboxTask("1"), anInboxTask("2")];
    const parents = {
      "1": {
        habit: { gen_params: { period: RecurringTaskPeriod.DAILY } } as Habit,
        chore: { gen_params: { period: RecurringTaskPeriod.DAILY } } as Chore,
      },
      "2": {
        habit: { gen_params: { period: RecurringTaskPeriod.WEEKLY } } as Habit,
        chore: { gen_params: { period: RecurringTaskPeriod.WEEKLY } } as Chore,
      },
    };

    expect(
      refIds(
        filterInboxTasksForDisplay(
          tasks,
          parents,
          {},
          {
            ...ALL_DATED,
            allowPeriodsIfHabit: [RecurringTaskPeriod.WEEKLY],
          },
        ),
      ),
    ).toEqual(["2"]);
    expect(
      refIds(
        filterInboxTasksForDisplay(
          tasks,
          parents,
          {},
          {
            ...ALL_DATED,
            allowPeriodsIfChore: [RecurringTaskPeriod.DAILY],
          },
        ),
      ),
    ).toEqual(["1"]);
  });

  it("reads the period of a recurring task from its timeline", () => {
    const tasks = [
      anInboxTask("day", { recurring_timeline: "2026,Q2,Jun,W25,D1" }),
      anInboxTask("week", { recurring_timeline: "2026,Q2,Jun,W25" }),
      anInboxTask("month", { recurring_timeline: "2026,Q2,Jun" }),
      anInboxTask("quarter", { recurring_timeline: "2026,Q2" }),
      anInboxTask("year", { recurring_timeline: "2026" }),
    ];
    const only = (period: RecurringTaskPeriod) =>
      refIds(
        filterInboxTasksForDisplay(
          tasks,
          {},
          {},
          {
            ...ALL_DATED,
            allowPeriodsForRecurringTasks: [period],
          },
        ),
      );

    expect(only(RecurringTaskPeriod.DAILY)).toEqual(["day"]);
    expect(only(RecurringTaskPeriod.WEEKLY)).toEqual(["week"]);
    expect(only(RecurringTaskPeriod.MONTHLY)).toEqual(["month"]);
    expect(only(RecurringTaskPeriod.QUARTERLY)).toEqual(["quarter"]);
    expect(only(RecurringTaskPeriod.YEARLY)).toEqual(["year"]);
    expect(() =>
      filterInboxTasksForDisplay(
        [anInboxTask("x", { recurring_timeline: "a,b,c,d,e,f" })],
        {},
        {},
        { ...ALL_DATED, allowPeriodsForRecurringTasks: [] },
      ),
    ).toThrow("Invalid timeline: a,b,c,d,e,f");
  });

  it("keeps a task that does not recur, whatever the periods", () => {
    expect(
      refIds(
        filterInboxTasksForDisplay(
          [anInboxTask("email", { recurring_timeline: null })],
          {},
          {},
          {
            ...ALL_DATED,
            allowPeriodsForRecurringTasks: [RecurringTaskPeriod.YEARLY],
          },
        ),
      ),
    ).toEqual(["email"]);
  });
});

describe("excludeInboxTasksAlreadyShown", () => {
  it("drops the tasks a tighter stack already shows", () => {
    const tasks = [anInboxTask("1"), anInboxTask("2")];

    expect(refIds(excludeInboxTasksAlreadyShown(tasks, [tasks[0]]))).toEqual([
      "2",
    ]);
    expect(excludeInboxTasksAlreadyShown(tasks, [])).toBe(tasks);
  });
});

describe("sorting inbox tasks", () => {
  const tasks = [
    anInboxTask("archived", {
      archived: true,
      due_date: "2026-01-01" as ADate,
    }),
    anInboxTask("late", { due_date: "2026-06-30" as ADate }),
    anInboxTask("undated", { eisen: Eisen.IMPORTANT_AND_URGENT }),
    anInboxTask("soon-hard", {
      due_date: "2026-06-10" as ADate,
      difficulty: Difficulty.HARD,
    }),
    anInboxTask("soon-urgent", {
      due_date: "2026-06-10" as ADate,
      eisen: Eisen.URGENT,
    }),
    anInboxTask("soon-key", { due_date: "2026-06-10" as ADate, is_key: true }),
  ];

  it("sorts by due date, then key, eisen and difficulty, archived last", () => {
    expect(refIds(sortInboxTasksNaturally(tasks))).toEqual([
      "soon-key",
      "soon-urgent",
      "soon-hard",
      "late",
      "undated",
      "archived",
    ]);
    expect(
      refIds(sortInboxTasksNaturally(tasks, { dueDateAscending: false })),
    ).toEqual([
      "undated",
      "late",
      "soon-key",
      "soon-urgent",
      "soon-hard",
      "archived",
    ]);
  });

  it("sorts by key, eisen and difficulty, then due date", () => {
    expect(refIds(sortInboxTasksByEisenAndDifficulty(tasks))).toEqual([
      "soon-key",
      "undated",
      "soon-urgent",
      "soon-hard",
      "archived",
      "late",
    ]);
    expect(
      refIds(
        sortInboxTasksByEisenAndDifficulty(tasks, { dueDateAscending: false }),
      ).slice(-2),
    ).toEqual(["late", "archived"]);
  });

  it("groups the tasks of a stack together, by stack name, loose ones last", () => {
    const stacked = [
      anInboxTask("loose"),
      anInboxTask("evening"),
      anInboxTask("morning-urgent", { eisen: Eisen.URGENT }),
      anInboxTask("morning"),
    ];
    const morning = { ref_id: "1", name: "Morning" } as HabitStack;
    const evening = { ref_id: "2", name: "Evening" } as HabitStack;
    const parents = {
      evening: { habitStack: evening },
      "morning-urgent": { habitStack: morning },
      morning: { choreStack: { ...morning } as unknown as ChoreStack },
    };

    expect(
      refIds(
        sortInboxTasksByHabitStackThenEisenAndDifficulty(stacked, parents),
      ),
    ).toEqual(["evening", "morning-urgent", "morning", "loose"]);
    expect(
      refIds(
        sortInboxTasksByHabitStackThenEisenAndDifficulty(
          [anInboxTask("b"), anInboxTask("a")],
          {},
          { dueDateAscending: false },
        ),
      ),
    ).toEqual(["b", "a"]);
  });

  it("orders stacks of the same name by id", () => {
    const first = { ref_id: "1", name: "Same" } as HabitStack;
    const second = { ref_id: "2", name: "Same" } as HabitStack;

    expect(
      refIds(
        sortInboxTasksByHabitStackThenEisenAndDifficulty(
          [anInboxTask("b"), anInboxTask("a")],
          { b: { habitStack: second }, a: { habitStack: first } },
        ),
      ),
    ).toEqual(["a", "b"]);
  });
});

describe("what may change about an inbox task", () => {
  it("lets the user edit the tasks they made, and move only todos and big plans", () => {
    for (const source of [TODO_TASK, BIG_PLAN, SLACK_TASK, EMAIL_TASK]) {
      expect(isInboxTaskCoreFieldEditable(source)).toBe(true);
    }
    expect(isInboxTaskCoreFieldEditable(HABIT)).toBe(false);
    expect(isInboxTaskCoreFieldEditable(METRIC)).toBe(false);

    expect(doesInboxTaskAllowChangingBigPlan(TODO_TASK)).toBe(true);
    expect(doesInboxTaskAllowChangingBigPlan(BIG_PLAN)).toBe(true);
    expect(doesInboxTaskAllowChangingBigPlan(CHORE)).toBe(false);
    expect(doesInboxTaskAllowChangingBigPlan(SLACK_TASK)).toBe(false);
  });

  it("guesses how long a task takes from its difficulty", () => {
    expect(
      inferDurationMinsFromInboxTask(
        anInboxTask("1", { difficulty: Difficulty.HARD }),
      ),
    ).toBe(60);
  });
});
