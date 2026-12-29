import { screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import type { Timestamp } from "@jupiter/webapi-client";
import {
  WorkspaceFeature,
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

  const updateArgs = () =>
    apiClient.inboxTasks.inboxTaskUpdate.mock.lastCall?.[0];

  it("saves one row, changing only its fields, and stays on the task", async () => {
    apiClient.inboxTasks.inboxTaskUpdate.mockResolvedValue({
      updated_inbox_task: { ref_id: "t" },
    } as never);

    const result = await page.action(
      actionArgs(
        PATH,
        { intent: "row", row: "eisen", eisen: Eisen.URGENT },
        PARAMS,
      ),
    );

    expect(updateArgs()).toEqual({
      ref_id: "t",
      name: { should_change: false },
      status: { should_change: false },
      is_key: { should_change: false },
      eisen: { should_change: true, value: Eisen.URGENT },
      difficulty: { should_change: false },
      actionable_date: { should_change: false },
      due_date: { should_change: false },
    });
    expect(result).toEqual({
      theType: "no-error-some-data",
      data: { updated_inbox_task: { ref_id: "t" } },
    });
  });

  it("sets both dates in one save, an empty one cleared", async () => {
    apiClient.inboxTasks.inboxTaskUpdate.mockResolvedValue({} as never);

    await page.action(
      actionArgs(
        PATH,
        {
          intent: "row",
          row: "dates",
          actionableDate: "",
          dueDate: "2026-06-13",
        },
        PARAMS,
      ),
    );

    expect(updateArgs()).toMatchObject({
      actionable_date: { should_change: true, value: undefined },
      due_date: { should_change: true, value: "2026-06-13" },
    });
  });

  it("keeps the score earned by marking it done, to show it", async () => {
    vi.mocked(saveScoreAction).mockClear();
    apiClient.inboxTasks.inboxTaskUpdate.mockResolvedValue({
      updated_inbox_task: { ref_id: "t" },
      record_score_result: {
        latest_task_score: 2,
        has_lucky_puppy_bonus: false,
        score_overview: aScoreOverview(),
      },
      record_streak_result: { has_new_any_task_day: true },
    } as never);

    const result = await page.action(
      actionArgs(
        PATH,
        { intent: "row", row: "status", status: InboxTaskStatus.DONE },
        PARAMS,
      ),
    );

    expect(updateArgs()).toMatchObject({
      status: { should_change: true, value: InboxTaskStatus.DONE },
    });
    // The page's tests run in a browser, whose responses hide their cookies.
    expect(saveScoreAction).toHaveBeenCalledWith(
      expect.objectContaining({ latest_task_score: 2 }),
      expect.objectContaining({ has_new_any_task_day: true }),
    );
    expect(result).toMatchObject({ type: "DataWithResponseInit" });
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

  it("shows what the WebAPI refused about a row", async () => {
    apiClient.inboxTasks.inboxTaskUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "x" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the inbox task page's revalidation", () => {
  const after = (form: Record<string, string>) => {
    const formData = new FormData();
    for (const [key, value] of Object.entries(form)) {
      formData.set(key, value);
    }
    const url = new URL(PATH, "http://localhost");
    return page.shouldRevalidate!({
      currentUrl: url,
      nextUrl: url,
      currentParams: {},
      nextParams: {},
      formMethod: "POST",
      formAction: PATH,
      formData,
      defaultShouldRevalidate: true,
    } as never);
  };

  it("does not load the task again after a row is saved, as the row shows it", () => {
    expect(after({ intent: "row", row: "eisen", eisen: "urgent" })).toBe(false);
  });

  it("loads it again after anything else", () => {
    expect(after({ intent: "archive" })).toBe(true);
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

  it("edits one's own task inline, a row a save, with no Save", async () => {
    const { posts, user } = showTask();

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveValue("Call mom");
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    await user.clear(name);
    await user.type(name, "Call dad{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Call dad" });
  });

  it("changes only the status of a task a habit made", async () => {
    const { posts, user } = showTask({
      info: {
        inbox_task: { ...TASK, owner: "Habit:std:h" },
        habit: aHabit("h", "Run"),
      },
    });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
    await user.click(screen.getByRole("button", { name: "Mark Done" }));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "status", status: InboxTaskStatus.DONE });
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
