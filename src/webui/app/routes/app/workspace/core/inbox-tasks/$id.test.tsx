import { screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Timestamp } from "@jupiter/webapi-client";
import {
  WorkspaceFeature,
  Difficulty,
  Eisen,
  InboxTaskStatus,
} from "@jupiter/webapi-client";
import { aWorkspace } from "@jupiter/core/workspaces/testing/workspace";
import { aTimePlan } from "@jupiter/core/apps/time_plans/testing/time-plan";
import { anActivity } from "@jupiter/core/apps/time_plans/testing/activity";
import { saveScoreAction } from "@jupiter/core/gamification/scores.server";
import { anInboxTask } from "@jupiter/core/common/sub/inbox_tasks/testing/inbox-task";
import { aChore } from "@jupiter/core/apps/chores/testing/chore";
import { aMetric } from "@jupiter/core/apps/metrics/testing/metric";
import { anOccasion, aPerson } from "@jupiter/core/apps/prm/testing/prm";
import { aHabit } from "@jupiter/core/apps/habits/testing/habit";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import {
  ARCHIVE_AND_REMOVE_INTENTS,
  expectPost,
  locationOf,
  withSummaries,
} from "@jupiter/core/testing/route-cases";
import { aScoreOverview } from "@jupiter/core/gamification/testing/score";

import * as page from "~/routes/app/workspace/core/inbox-tasks/$id";

vi.mock("@jupiter/core/gamification/scores.server", async (importOriginal) => {
  const actual =
    await importOriginal<
      typeof import("@jupiter/core/gamification/scores.server")
    >();
  return { ...actual, saveScoreAction: vi.fn(actual.saveScoreAction) };
});

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/inbox-tasks/t";
const PARAMS = { id: "t" };
const LIST = "/app/workspace/core/inbox-tasks";
const FIELDS = {
  namespace: "TodoTask:std",
  name: "Water the plants",
  status: InboxTaskStatus.NOT_STARTED,
  isKey: "on",
  eisen: Eisen.URGENT,
  difficulty: Difficulty.EASY,
  actionableDate: "2026-06-10",
  dueDate: "2026-06-13",
};

describe("the inbox task page's loader", () => {
  it("loads the task and the time plans it is in", async () => {
    withSummaries();
    apiClient.inboxTasks.inboxTaskLoad.mockResolvedValue({
      inbox_task: { ref_id: "t" },
    } as never);
    apiClient.timePlans.timePlanActivityFindForTarget.mockResolvedValue({
      entries: [{ time_plan: { ref_id: "tp" } }],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      info: { inbox_task: { ref_id: "t" } },
      timePlanEntries: [{ time_plan: { ref_id: "tp" } }],
    });
    expect(
      apiClient.timePlans.timePlanActivityFindForTarget,
    ).toHaveBeenCalledWith({
      allow_archived: true,
      target: "InboxTask:std:t",
    });
  });

  it("leaves the time plans out when they are off", async () => {
    withSummaries([WorkspaceFeature.TIME_PLANS]);
    apiClient.inboxTasks.inboxTaskLoad.mockResolvedValue({
      inbox_task: { ref_id: "t" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      timePlanEntries: undefined,
    });
    expect(
      apiClient.timePlans.timePlanActivityFindForTarget,
    ).not.toHaveBeenCalled();
  });

  it("is not found for a task that is not there", async () => {
    withSummaries();
    apiClient.inboxTasks.inboxTaskLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the inbox task page's action", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("saves every field of a task one made, and goes back to the inbox", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", ...FIELDS },
      calls: "inboxTasks.inboxTaskUpdate",
      with: {
        ref_id: "t",
        name: { should_change: true, value: "Water the plants" },
        status: { should_change: true, value: InboxTaskStatus.NOT_STARTED },
        is_key: { should_change: true, value: true },
        eisen: { should_change: true, value: Eisen.URGENT },
        difficulty: { should_change: true, value: Difficulty.EASY },
        actionable_date: { should_change: true, value: "2026-06-10" },
        due_date: { should_change: true, value: "2026-06-13" },
      },
      to: LIST,
    });
  });

  it("changes only the status and the dates of a generated task", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "update",
        ...FIELDS,
        namespace: "Habit:std",
        actionableDate: "",
        dueDate: "",
      },
      calls: "inboxTasks.inboxTaskUpdate",
      with: {
        ref_id: "t",
        name: { should_change: false },
        status: { should_change: true, value: InboxTaskStatus.NOT_STARTED },
        is_key: { should_change: false },
        eisen: { should_change: false },
        difficulty: { should_change: false },
        actionable_date: { should_change: true, value: undefined },
        due_date: { should_change: true, value: undefined },
      },
      to: LIST,
    });
  });

  it.each([
    ["mark-done", InboxTaskStatus.DONE],
    ["mark-not-done", InboxTaskStatus.NOT_DONE],
    ["start", InboxTaskStatus.IN_PROGRESS],
    ["restart", InboxTaskStatus.IN_PROGRESS],
    ["block", InboxTaskStatus.BLOCKED],
    ["stop", InboxTaskStatus.NOT_STARTED],
    ["reactivate", InboxTaskStatus.NOT_STARTED],
  ])("does %s by moving the task to %s", async (intent, status) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { ...FIELDS, intent },
      calls: "inboxTasks.inboxTaskUpdate",
      with: expect.objectContaining({
        status: { should_change: true, value: status },
      }),
      to: LIST,
    });
  });

  it("hands the score a done task earned to the inbox in a cookie", async () => {
    apiClient.inboxTasks.inboxTaskUpdate.mockResolvedValue({
      record_score_result: {
        latest_task_score: 2,
        has_lucky_puppy_bonus: false,
        score_overview: aScoreOverview(),
      },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { ...FIELDS, intent: "mark-done" }, PARAMS),
    );

    expect(locationOf(result)).toBe(LIST);
    // The page's tests run in a browser, whose responses hide their cookies.
    expect(saveScoreAction).toHaveBeenCalledWith(
      expect.objectContaining({ latest_task_score: 2 }),
    );
  });

  it.each([
    ["delay-1-day", "2026-06-16", "2026-06-19"],
    ["delay-1-week", "2026-06-22", "2026-06-25"],
    ["delay-1-month", "2026-07-15", "2026-07-18"],
  ])(
    "does %s from today, keeping the days between the dates",
    async (intent, actionable, due) => {
      vi.useFakeTimers({ toFake: ["Date"] });
      vi.setSystemTime(new Date(2026, 5, 15, 12));

      await expectPost(page.action, {
        path: PATH,
        params: PARAMS,
        form: { ...FIELDS, intent },
        calls: "inboxTasks.inboxTaskUpdate",
        with: {
          ref_id: "t",
          name: { should_change: false },
          status: { should_change: false },
          is_key: { should_change: false },
          eisen: { should_change: false },
          difficulty: { should_change: false },
          actionable_date: { should_change: true, value: actionable },
          due_date: { should_change: true, value: due },
        },
        to: LIST,
      });
    },
  );

  it.each([
    ["only a due date", { actionableDate: "" }, "2026-06-16"],
    ["no due date", { dueDate: "" }, undefined],
  ])("delays a task with %s", async (_, dates, due) => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date(2026, 5, 15, 12));

    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { ...FIELDS, ...dates, intent: "delay-1-day" },
      calls: "inboxTasks.inboxTaskUpdate",
      with: expect.objectContaining({
        actionable_date: { should_change: true, value: "2026-06-16" },
        due_date: { should_change: true, value: due },
      }),
      to: LIST,
    });
  });

  it.each(ARCHIVE_AND_REMOVE_INTENTS)(
    "does %s and goes back to the inbox",
    async (intent, verb) => {
      await expectPost(page.action, {
        path: PATH,
        params: PARAMS,
        form: { intent },
        calls: `inboxTasks.inboxTask${verb}`,
        with: { ref_id: "t" },
        to: LIST,
      });
    },
  );

  it("shows what the WebAPI refused", async () => {
    apiClient.inboxTasks.inboxTaskUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { ...FIELDS, intent: "update" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the inbox task page, shown", () => {
  const TASK = anInboxTask("t", { name: "Call mom" as never });

  function showTask(
    options: {
      ownerId?: string;
      archived?: boolean;
      timePlanEntries?: unknown[];
      closed?: WorkspaceFeature[];
      info?: object;
    } = {},
  ) {
    const posts = recordPosts();
    const task = { ...TASK, archived: options.archived ?? false };
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/core/inbox-tasks/:id",
      loaderData: {
        info: {
          inbox_task: task,
          owner: { ref_id: options.ownerId ?? "1" },
          todo_task: { ref_id: "t" },
          ...options.info,
        },
        timePlanEntries: options.timePlanEntries,
      },
      action: posts.action,
      topLevelInfo: { workspace: aWorkspace(options.closed ?? []) },
    });
    return { posts, ...rendered };
  }

  it("edits one's own task, and saves it", async () => {
    const { posts, user } = showTask();

    const name = await screen.findByDisplayValue("Call mom");
    expect(name).toBeEnabled();
    await user.click(screen.getByRole("button", { name: "Save" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "update",
        name: "Call mom",
      });
  });

  it("says when its habit or chore was edited and not synced", async () => {
    const pending = { sync_pending_since: "2026-06-02T09:00:00Z" as Timestamp };
    showTask({
      info: {
        habit: aHabit("h", "Run", pending),
        chore: aChore("c", "Sweep", pending),
        metric: aMetric("m", { name: "Weight" as never, ...pending }),
      },
    });

    expect(await screen.findByText(/Its habit, Run, was edited/u)).toBeTruthy();
    expect(screen.getByText(/Its chore, Sweep, was edited/u)).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "Go to chore" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/chores/chores/c");
    expect(
      screen.getByRole("link", { name: "Go to metric" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/metrics/m/details");
    expect(
      screen.getByRole("link", { name: "Go to habit" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/habits/habits/h");
  });

  it("says when its person or occasion was edited and not synced", async () => {
    const pending = { sync_pending_since: "2026-06-02T09:00:00Z" as Timestamp };
    showTask({
      info: {
        person: aPerson("p", {
          ...pending,
          synced: {
            name: "Grace" as never,
            catch_up_params: null,
            synced_time: "2026-06-01T09:00:00Z" as never,
          },
        }),
        occasion: anOccasion("o", "20 Jun", {
          name: "Birthday" as never,
          person_ref_id: "p",
          ...pending,
        }),
      },
    });

    // The person is named as the task has it, by its contact.
    expect(
      await screen.findByText(/Its person, Grace, was edited/u),
    ).toBeTruthy();
    expect(
      screen.getByText(/Its occasion, Birthday, was edited/u),
    ).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "Go to person" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/prm/persons/p");
    expect(
      screen.getByRole("link", { name: "Go to occasion" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/prm/persons/p/occasions/o");
  });

  it("says nothing of a habit or chore in sync", async () => {
    showTask({
      info: { habit: aHabit("h", "Run"), chore: aChore("c", "Sweep") },
    });

    await screen.findByDisplayValue("Call mom");
    expect(document.getElementById("habit-sync-banner")).toBeNull();
    expect(document.getElementById("chore-sync-banner")).toBeNull();
    expect(document.getElementById("metric-sync-banner")).toBeNull();
    expect(document.getElementById("person-sync-banner")).toBeNull();
    expect(document.getElementById("occasion-sync-banner")).toBeNull();
  });

  it("lists the time plans the task is in, and adds it to more", async () => {
    showTask({
      timePlanEntries: [
        {
          time_plan: aTimePlan("p"),
          time_plan_activity: anActivity("a", "InboxTask:std:t", {
            time_plan_ref_id: "p",
          }),
        },
      ],
    });

    expect(await screen.findByText("Time Plans")).toBeTruthy();
    expect(screen.getAllByText("Weekly plan for 2026 W25")).not.toHaveLength(0);
    expect(screen.getByRole("link", { name: "Add" })).toHaveAttribute(
      "href",
      "/app/workspace/apps/time-plans/add-inbox-task-to-plans?inboxTaskRefId=t",
    );
  });

  it("has no time plans when they are off", async () => {
    showTask({ timePlanEntries: [], closed: [WorkspaceFeature.TIME_PLANS] });

    expect(await screen.findByDisplayValue("Call mom")).toBeTruthy();
    expect(screen.queryByText("Time Plans")).toBeNull();
  });

  it("archives one's own task, once asked to confirm", async () => {
    const { posts, user } = showTask();

    await user.click(await screen.findByRole("button", { name: "Menu" }));
    await user.click(screen.getByRole("menuitem", { name: /Archive…/u }));
    await user.click(await screen.findByRole("button", { name: /Yes/u }));

    await expect.poll(() => posts.last()).toMatchObject({ intent: "archive" });
  });

  it.each([
    ["someone else's task", { ownerId: "2" }],
    ["an archived task", { archived: true }],
  ])("only shows %s", async (_, options) => {
    showTask(options);

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/core/inbox-tasks/:id",
    notFound: "Could not find inbox task #t!",
    error: "There was an error loading inbox task #t! Please try again!",
  });
});
