import type {
  Aspect,
  EntityLink,
  InboxTask,
  UserLight,
} from "@jupiter/webapi-client";
import { RecurringTaskPeriod, WorkspaceFeature } from "@jupiter/webapi-client";
import { fireEvent, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import * as page from "#/core/apps/time_plans/routes/time-plans/$id/$activityId";
import { aBigPlan, aBigPlanLoad } from "#/core/apps/big_plans/testing/big-plan";
import { aChore, aChoreStack } from "#/core/apps/chores/testing/chore";
import { aHabit, aHabitStack } from "#/core/apps/habits/testing/habit";
import { aLifePlan } from "#/core/apps/life_plan/testing/life-plan";
import type { TimePlanEntitySnapshot } from "#/core/apps/time_plans/store/store";
import { anActivity } from "#/core/apps/time_plans/testing/activity";
import { inAPlan } from "#/core/apps/time_plans/testing/in-a-plan";
import { aTimePlan } from "#/core/apps/time_plans/testing/time-plan";
import { aTodoTask } from "#/core/apps/todo/testing/todo-task";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { aNote } from "#/core/common/sub/notes/testing/note";
import { anInDayBlock } from "#/core/common/sub/time_events/testing/in-day-entry";
import { renderRoute } from "#/core/testing/render";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/tp/a";
const PARAMS = { id: "tp", activityId: "a" };

describe("the time plan activity panel", () => {
  it("loads the activity, its target and its time events", async () => {
    apiClient.timePlans.timePlanActivityLoadForPanel.mockResolvedValue({
      time_plan_activity: { ref_id: "a" },
      target_habit: { ref_id: "h" },
      target_habit_info: { streak: [] },
      time_event_blocks: [{ ref_id: "e" }],
      stack_inbox_tasks: [{ ref_id: "i" }],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      timePlanActivity: { ref_id: "a" },
      targetHabit: { ref_id: "h" },
      targetHabitInfo: { streak: [] },
      stackInboxTasks: [],
      choreStackInboxTasks: [],
      activityTimeEventBlocks: [{ ref_id: "e" }],
    });
    expect(
      apiClient.timePlans.timePlanActivityLoadForPanel,
    ).toHaveBeenCalledWith({
      ref_id: "a",
      allow_archived: true,
    });
  });

  it.each([
    ["target_habit_stack", "stackInboxTasks", "choreStackInboxTasks"],
    ["target_chore_stack", "choreStackInboxTasks", "stackInboxTasks"],
  ])(
    "gives the tasks of a stack to the panel of its %s",
    async (target, has, hasNot) => {
      apiClient.timePlans.timePlanActivityLoadForPanel.mockResolvedValue({
        time_plan_activity: { ref_id: "a" },
        [target]: { ref_id: "s" },
        stack_inbox_tasks: [{ ref_id: "i" }],
        time_event_blocks: [],
      } as never);

      expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
        [has]: [{ ref_id: "i" }],
        [hasNot]: [],
      });
    },
  );

  it("is not found for an activity that is not there", async () => {
    apiClient.timePlans.timePlanActivityLoadForPanel.mockRejectedValue(
      makeApiError(404),
    );

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

const ADA: UserLight = {
  ref_id: "1",
  name: "Ada",
  email_address: "ada@example.com",
} as UserLight;
const WORK = { ref_id: "3", name: "Work" } as Aspect;
const PLAN = aTimePlan("9");

// What every target's details have, beyond the target.
function details(entity: string) {
  return {
    aspect: WORK,
    chapter: null,
    goal: null,
    tags: [],
    contacts: [],
    location: null,
    note: null,
    owner: ADA,
    access_status: anAccessStatus(entity),
  };
}

function tasks(owner: string, ...names: string[]): InboxTask[] {
  return names.map((name, index) =>
    anInboxTask(`${owner.split(":")[2]}${index}`, {
      name: name as never,
      owner: owner as EntityLink,
    }),
  );
}

function recurring(owner: string, ...names: string[]) {
  return {
    inbox_tasks: tasks(owner, ...names),
    inbox_tasks_total_cnt: names.length,
    inbox_tasks_page_size: 20,
    time_event_blocks: [],
  };
}

const NOTHING = {
  targetInboxTask: null,
  targetInboxTaskInfo: null,
  targetBigPlan: null,
  targetBigPlanInfo: null,
  targetTodoTask: null,
  targetTodoTaskInfo: null,
  targetHabit: null,
  targetHabitInfo: null,
  targetHabitStack: null,
  targetHabitStackInfo: null,
  targetChore: null,
  targetChoreInfo: null,
  targetChoreStack: null,
  targetChoreStackInfo: null,
  stackInboxTasks: [],
  choreStackInboxTasks: [],
  activityTimeEventBlocks: [],
};

const PAPERS = anInboxTask("40", { name: "File the papers" as never });
const MOVE = aBigPlan("3", "Move house", { aspect_ref_id: "3" as never });
const REPORT = aTodoTask("4", { name: "Write the report" as never });
const REPORT_TASK = anInboxTask("41", {
  name: "Write the report" as never,
  owner: "TodoTask:std:4" as EntityLink,
});
const RUN = aHabit("5", "Run");
const DISHES = aChore("7", "Dishes");
const MORNING = aHabitStack("8", "Morning");
const STRETCH = aHabit("6", "Stretch", { stack_ref_id: "8" as never });
const TIDY = aChoreStack("9", "Tidy up");
const SWEEP = aChore("10", "Sweep", { stack_ref_id: "9" as never });

// What the panel loads for an activity for each kind of target.
const FOR = {
  inboxTask: {
    target: "InboxTask:std:40",
    loaded: {
      targetInboxTask: PAPERS,
      targetInboxTaskInfo: {
        inbox_task: PAPERS,
        owner: ADA,
        access_status: anAccessStatus("InboxTask:std:40"),
      },
    },
  },
  bigPlan: {
    target: "BigPlan:std:3",
    loaded: {
      targetBigPlan: MOVE,
      targetBigPlanInfo: aBigPlanLoad(MOVE, {
        ...details("BigPlan:std:3"),
        inbox_tasks: tasks("BigPlan:std:3", "Pack the books", "Book a van"),
      }),
    },
  },
  todoTask: {
    target: "TodoTask:std:4",
    loaded: {
      targetTodoTask: REPORT,
      targetTodoTaskInfo: {
        ...details("TodoTask:std:4"),
        todo_task: REPORT,
        inbox_task: REPORT_TASK,
        time_event_blocks: [],
      },
    },
  },
  habit: {
    target: "Habit:std:5",
    loaded: {
      targetHabit: RUN,
      targetHabitInfo: {
        ...details("Habit:std:5"),
        ...recurring("Habit:std:5", "Run on Monday"),
        habit: RUN,
        stack: null,
        streak_marks: [],
        streak_mark_earliest_date: "2026-06-01",
        streak_mark_latest_date: "2026-06-21",
        streak_inactive_periods: [],
      },
    },
  },
  chore: {
    target: "Chore:std:7",
    loaded: {
      targetChore: DISHES,
      targetChoreInfo: {
        ...details("Chore:std:7"),
        ...recurring("Chore:std:7", "Dishes on Monday"),
        chore: DISHES,
        stack: null,
      },
    },
  },
  habitStack: {
    target: "HabitStack:std:8",
    loaded: {
      targetHabitStack: MORNING,
      targetHabitStackInfo: {
        ...details("HabitStack:std:8"),
        habit_stack: MORNING,
        habits: [STRETCH],
      },
      stackInboxTasks: tasks("Habit:std:6", "Stretch on Monday"),
    },
  },
  choreStack: {
    target: "ChoreStack:std:9",
    loaded: {
      targetChoreStack: TIDY,
      targetChoreStackInfo: {
        ...details("ChoreStack:std:9"),
        chore_stack: TIDY,
        chores: [SWEEP],
      },
      choreStackInboxTasks: tasks("Chore:std:10", "Sweep on Monday"),
    },
  },
};
type Kind = keyof typeof FOR;

function thePlan(rest: Record<string, unknown> = {}) {
  return {
    timePlan: PLAN,
    accessStatus: anAccessStatus("TimePlan:std:9"),
    activities: [],
    activityTimeEventBlocks: [],
    lifePlan: aLifePlan(),
    allAspects: [],
    allChapters: [],
    allGoals: [],
    allMilestones: [],
    allBigPlans: [],
    allTags: [],
    allContacts: [],
    allStacks: [MORNING],
    allChoreStacks: [TIDY],
    allHabits: [RUN, STRETCH],
    allChores: [DISHES, SWEEP],
    ...rest,
  };
}

function showPanel(
  kind: Kind,
  options: {
    activity?: Partial<ReturnType<typeof anActivity>>;
    loaded?: Record<string, unknown>;
    plan?: Record<string, unknown>;
    snapshot?: TimePlanEntitySnapshot;
    query?: string;
    phone?: boolean;
    without?: WorkspaceFeature[];
  } = {},
) {
  const activity = anActivity("22", FOR[kind].target, {
    time_plan_ref_id: "9",
    ...options.activity,
  });
  return renderRoute(page, {
    path: `/app/workspace/apps/time-plans/9/22${options.query ?? ""}`,
    pattern: "/app/workspace/apps/time-plans/:id/:activityId",
    parentData: {
      id: "apps/time-plans/$id",
      loaderData: thePlan({ activities: [activity], ...options.plan }),
    },
    wrapper: inAPlan(options.snapshot),
    phone: options.phone,
    loaderData: {
      ...NOTHING,
      timePlanActivity: activity,
      ...FOR[kind].loaded,
      ...options.loaded,
    },
    topLevelInfo:
      options.without === undefined
        ? {}
        : { workspace: aWorkspace(options.without) },
    routes: [
      {
        path: "/app/workspace/apps/time-plans/:id",
        Component: () => <p>The plan</p>,
      },
    ],
  });
}

const AT_NINE = anInDayBlock({
  ref_id: "60" as never,
  owner: "TimePlanActivity:std:22" as never,
});

const MUTATIONS = "/app/workspace/apps/time-plans/mutations";
const STATUS_ACTION = "/app/workspace/core/inbox-tasks/update-status-and-eisen";

async function save(index: number): Promise<HTMLElement> {
  return (await screen.findAllByRole("button", { name: "Save" }))[index];
}

function answerWith(body: unknown = { theType: "no-error-no-data" }) {
  const run = vi.fn(
    async () => new Response(JSON.stringify(body), { status: 200 }),
  );
  vi.stubGlobal("fetch", run);
  return run;
}

function posts(run: ReturnType<typeof answerWith>): string[] {
  return run.mock.calls.map((call) => String((call as unknown[])[0]));
}

// Shown as text, or as the value of a box.
function seen(text: string): boolean {
  return (
    screen.queryAllByText(text).length +
      screen.queryAllByDisplayValue(text).length >
    0
  );
}

describe("the time plan activity panel's page", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it.each([
    ["inboxTask", "File the papers"],
    ["bigPlan", "Pack the books"],
    ["todoTask", "Write the report"],
    ["habit", "Run on Monday"],
    ["chore", "Dishes on Monday"],
    ["habitStack", "Stretch on Monday"],
    ["choreStack", "Sweep on Monday"],
  ] as Array<[Kind, string]>)(
    "shows the activity for a %s, with what it is for",
    async (kind, shown) => {
      showPanel(kind);

      await waitFor(() => expect(seen(shown)).toBe(true));
      expect(screen.getByText("Kind")).toBeTruthy();
    },
  );

  it("saves the activity, and goes back to the plan", async () => {
    const run = answerWith();
    const { user } = showPanel("inboxTask");

    await user.click(await save(0));

    expect(await screen.findByText("The plan")).toBeTruthy();
    expect(posts(run)).toEqual([`${MUTATIONS}/update-activity`]);
  });

  it.each([
    ["inboxTask", "Mark Done", `${MUTATIONS}/update-inbox-task`],
    ["todoTask", "Mark Done", `${MUTATIONS}/update-todo-task`],
    ["bigPlan", "Save", `${MUTATIONS}/update-big-plan`],
    ["habit", "Save", `${MUTATIONS}/update-habit`],
    ["chore", "Save", `${MUTATIONS}/update-chore`],
    ["habitStack", "Save", `${MUTATIONS}/update-habit-stack`],
    ["choreStack", "Save", `${MUTATIONS}/update-chore-stack`],
  ] as Array<[Kind, string, string]>)(
    "saves the %s it is for with %s",
    async (kind, button, action) => {
      const run = answerWith();
      const { user } = showPanel(kind);

      const buttons = await screen.findAllByRole("button", { name: button });
      await user.click(buttons[button === "Save" ? 1 : 0]);

      expect(await screen.findByText("The plan")).toBeTruthy();
      await waitFor(() => expect(posts(run)).toEqual([action]));
    },
  );

  it.each(["habit", "chore"] as Kind[])(
    "regenerates the tasks of the %s",
    async (kind) => {
      const run = answerWith();
      const { user } = showPanel(kind);

      await user.click(await screen.findByRole("button", { name: "Gen" }));

      await waitFor(() =>
        expect(posts(run)).toEqual([`${MUTATIONS}/regen-${kind}`]),
      );
    },
  );

  it.each(["bigPlan", "habit", "chore"] as Kind[])(
    "marks a task of the %s done and not done",
    async (kind) => {
      const run = answerWith();
      const { user } = showPanel(kind);

      await user.click(
        (await screen.findAllByRole("button", { name: "Mark done" }))[0],
      );
      await user.click(
        screen.getAllByRole("button", { name: "Mark not done" })[0],
      );

      await waitFor(() =>
        expect(posts(run)).toEqual([STATUS_ACTION, STATUS_ACTION]),
      );
    },
  );

  it.each([
    ["bigPlan", "BigPlan:std:3"],
    ["todoTask", "TodoTask:std:4"],
    ["habit", "Habit:std:5"],
    ["chore", "Chore:std:7"],
    ["habitStack", "HabitStack:std:8"],
    ["choreStack", "ChoreStack:std:9"],
  ] as Array<[Kind, string]>)(
    "makes a note for the %s, and shows it",
    async (kind) => {
      const run = answerWith({
        theType: "no-error-some-data",
        data: { new_note: aNote() },
      });
      const { user } = showPanel(kind);

      await user.click(await screen.findByRole("button", { name: "Create" }));

      expect(await screen.findByText("Walk at dawn")).toBeTruthy();
      expect(posts(run)).toEqual([`${MUTATIONS}/create-note`]);
      expect(screen.getByRole("button", { name: "Create" })).toBeDisabled();
    },
  );

  it("shows the note a target has", async () => {
    showPanel("habit", {
      loaded: {
        targetHabitInfo: {
          ...FOR.habit.loaded.targetHabitInfo,
          note: aNote(),
        },
      },
    });

    expect(await screen.findByText("Walk at dawn")).toBeTruthy();
  });

  it.each([
    ["habit", "Run"],
    ["chore", "Dishes"],
  ] as Array<[Kind, string]>)(
    "offers to regenerate a %s saved with other tasks to make",
    async (kind, name) => {
      const run = answerWith({
        theType: "no-error-some-data",
        data: {
          [`updated_${kind}`]: kind === "habit" ? RUN : DISHES,
        },
      });
      const { user } = showPanel(kind);

      await user.click(await screen.findByLabelText("Suspended"));
      await user.click(await save(1));

      expect(
        await screen.findByText(new RegExp(`"${name}" was saved`, "u")),
      ).toBeTruthy();
      await user.click(screen.getByRole("button", { name: "Regenerate" }));
      await waitFor(() =>
        expect(posts(run)).toEqual([
          `${MUTATIONS}/update-${kind}`,
          `${MUTATIONS}/regen-${kind}`,
        ]),
      );
    },
  );

  it.each(["habit", "chore"] as Kind[])(
    "offers nothing when saving the %s fails",
    async (kind) => {
      answerWith({ theType: "some-error-no-data", globalError: "Nope" });
      const { user } = showPanel(kind);

      await user.click(await screen.findByLabelText("Suspended"));
      await user.click(await save(1));

      expect(await screen.findByText("Nope")).toBeTruthy();
      expect(screen.queryByRole("button", { name: "Regenerate" })).toBeNull();
    },
  );

  it("makes no note when making it fails", async () => {
    answerWith({ theType: "some-error-no-data", globalError: "Nope" });
    const { user } = showPanel("habit");

    await user.click(await screen.findByRole("button", { name: "Create" }));

    expect(await screen.findByText("Nope")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Create" })).toBeEnabled();
  });

  it.each([
    [false, "Archive…", "archive-activity"],
    [true, "Delete permanently…", "remove-activity"],
  ])(
    "archives or removes the activity, archived already %s",
    async (archived, entry, action) => {
      const run = answerWith();
      const { user } = showPanel("inboxTask", { activity: { archived } });

      await user.click(await screen.findByRole("button", { name: "Menu" }));
      await user.click(
        screen.getByRole("menuitem", { name: new RegExp(entry, "u") }),
      );
      await user.click(await screen.findByRole("button", { name: /Yes/u }));

      expect(await screen.findByText("The plan")).toBeTruthy();
      expect(posts(run)).toEqual([`${MUTATIONS}/${action}`]);
    },
  );

  it("can't change an archived activity", async () => {
    showPanel("inboxTask", { activity: { archived: true } });

    expect(await save(0)).toBeDisabled();
  });

  it("can't change the activity of a plan only shared to read", async () => {
    showPanel("inboxTask", {
      plan: {
        accessStatus: anAccessStatus("TimePlan:std:9", "READER" as never),
      },
    });

    expect(await save(0)).toBeDisabled();
  });

  it.each([
    ["Save", "update-time-event"],
    ["Remove Event", "archive-time-event"],
  ])(
    "edits the time event the calendar opened it on, with %s",
    async (button, action) => {
      const run = answerWith();
      showPanel("inboxTask", {
        loaded: { activityTimeEventBlocks: [AT_NINE] },
        query: "?timeEventRefId=60",
      });

      expect(await screen.findByText("Time Event")).toBeTruthy();
      // The editor's buttons sit under the panel's footer, which takes the
      // pointer in a DOM with no layout.
      const buttons = await screen.findAllByRole("button", { name: button });
      fireEvent.click(buttons[buttons.length - 1]);

      await waitFor(() =>
        expect(posts(run)).toEqual([`${MUTATIONS}/${action}`]),
      );
      expect(await screen.findByText("Activity Time Events")).toBeTruthy();
    },
  );

  it("shows no time event for one the calendar didn't open it on", async () => {
    showPanel("inboxTask", {
      loaded: { activityTimeEventBlocks: [AT_NINE] },
      query: "?timeEventRefId=61",
    });

    expect(await screen.findByText("Activity Time Events")).toBeTruthy();
    expect(screen.queryByText("Time Event")).toBeNull();
  });

  it.each([
    ["habitStack", "Habit:std:6"],
    ["choreStack", "Chore:std:10"],
  ] as Array<[Kind, string]>)(
    "lists the time events of the members of a %s too, once",
    async (kind, member) => {
      const own = anInDayBlock({
        ref_id: "60" as never,
        owner: "TimePlanActivity:std:22" as never,
      });
      const ofMember = anInDayBlock({
        ref_id: "61" as never,
        owner: "TimePlanActivity:std:23" as never,
      });
      const ofOther = anInDayBlock({
        ref_id: "62" as never,
        owner: "TimePlanActivity:std:24" as never,
      });
      const activities = [
        anActivity("22", FOR[kind].target, { time_plan_ref_id: "9" }),
        anActivity("23", member, { time_plan_ref_id: "9" }),
        anActivity("24", "Habit:std:5", { time_plan_ref_id: "9" }),
      ];
      showPanel(kind, {
        loaded: { activityTimeEventBlocks: [own] },
        plan: { activities },
        snapshot: { activities, timeEventBlocks: [own, ofMember, ofOther] },
      });

      expect(await screen.findByText("2 events")).toBeTruthy();
    },
  );

  it("adds time events to a week's plan, but not a month's", async () => {
    showPanel("bigPlan");
    expect(await screen.findByRole("link", { name: "Add" })).toHaveAttribute(
      "href",
      expect.stringContaining(
        "/app/workspace/apps/time-plans/9/new-activity-time-event?timePlanActivityRefId=22&date=",
      ),
    );
  });

  it("adds no time events or inbox tasks in a month's plan", async () => {
    showPanel("bigPlan", {
      plan: {
        timePlan: aTimePlan("9", { period: RecurringTaskPeriod.MONTHLY }),
      },
    });

    expect(await screen.findByText("Activity Time Events")).toBeTruthy();
    expect(screen.queryByRole("link", { name: "Add" })).toBeNull();
    expect(screen.queryByRole("link", { name: "New Inbox Task" })).toBeNull();
  });

  it("adds inbox tasks to the big plan, unless it is archived", async () => {
    const { unmount } = showPanel("bigPlan");
    expect(
      await screen.findByRole("link", { name: "New Inbox Task" }),
    ).toBeTruthy();
    unmount();

    showPanel("bigPlan", {
      loaded: { targetBigPlan: { ...MOVE, archived: true } },
    });
    expect(await screen.findByText("Pack the books")).toBeTruthy();
    expect(screen.queryByRole("link", { name: "New Inbox Task" })).toBeNull();
  });

  it.each([
    ["bigPlan", WorkspaceFeature.BIG_PLANS, "Pack the books"],
    ["todoTask", WorkspaceFeature.TODO_TASK, "Write the report"],
    ["habit", WorkspaceFeature.HABITS, "Run on Monday"],
    ["habitStack", WorkspaceFeature.HABITS, "Stretch on Monday"],
    ["chore", WorkspaceFeature.CHORES, "Dishes on Monday"],
    ["choreStack", WorkspaceFeature.CHORES, "Sweep on Monday"],
  ] as Array<[Kind, WorkspaceFeature, string]>)(
    "shows nothing of a %s with %s off",
    async (kind, feature, name) => {
      showPanel(kind, {
        without: [feature, WorkspaceFeature.SCHEDULE],
      });

      expect(await screen.findByText("Kind")).toBeTruthy();
      expect(seen(name)).toBe(false);
      expect(screen.queryByText("Activity Time Events")).toBeNull();
    },
  );

  it("shows what the plan's store holds of the target, over the loader's", async () => {
    showPanel("todoTask", {
      snapshot: {
        todoTasks: [{ ...REPORT, name: "Write the final report" as never }],
      },
    });

    expect(
      await screen.findByDisplayValue("Write the final report"),
    ).toBeTruthy();
  });

  it.each([
    [404, "Could not find activity 22 in time plan 9!"],
    [
      500,
      "There was an error loading activity 22 in time plan 9! Please try again!",
    ],
  ])("explains a %s", async (status, message) => {
    renderRoute(page, {
      path: "/app/workspace/apps/time-plans/9/22",
      pattern: "/app/workspace/apps/time-plans/:id/:activityId",
      loader: () => {
        throw new Response("", { status });
      },
    });

    expect(await screen.findByText(message)).toBeTruthy();
  });

  it.each([
    "bigPlan",
    "todoTask",
    "habit",
    "habitStack",
    "chore",
    "choreStack",
  ] as Kind[])(
    "shows a %s without the life plan's lists, as with the life plan off",
    async (kind) => {
      showPanel(kind, {
        plan: {
          allAspects: null,
          allChapters: null,
          allGoals: null,
          allMilestones: null,
          allBigPlans: null,
        },
      });

      expect(await screen.findByText("Kind")).toBeTruthy();
    },
  );

  it.each(["habit", "habitStack", "choreStack"] as Kind[])(
    "lists the tasks of a %s shared with no access status, on a phone",
    async (kind) => {
      const [infoKey, info] = Object.entries(FOR[kind].loaded).find(([key]) =>
        key.endsWith("Info"),
      ) as [string, Record<string, unknown>];
      showPanel(kind, {
        loaded: { [infoKey]: { ...info, access_status: null } },
        phone: true,
      });

      expect(await screen.findByText(/on Monday/u)).toBeTruthy();
    },
  );

  it.each([
    ["habit", "From Habit Inbox Tasks"],
    ["chore", "From Chore Inbox Tasks"],
  ] as Array<[Kind, string]>)(
    "adds tasks of the %s to a week's plan, not a month's",
    async (kind, link) => {
      const { unmount } = showPanel(kind);
      expect(await screen.findByRole("link", { name: link })).toBeTruthy();
      unmount();

      showPanel(kind, {
        plan: {
          timePlan: aTimePlan("9", { period: RecurringTaskPeriod.MONTHLY }),
        },
      });
      expect(await screen.findByText(/on Monday/u)).toBeTruthy();
      expect(screen.queryByRole("link", { name: link })).toBeNull();
    },
  );
});
