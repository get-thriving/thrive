import { screen } from "@testing-library/react";
import type { EntityLink } from "@jupiter/webapi-client";
import { afterEach, describe, expect, it, vi } from "vitest";
import { Difficulty, InboxTaskStatus } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { saveScoreAction } from "#/core/gamification/scores.server";
import * as page from "#/core/apps/big_plans/routes/big-plans/$id/inbox-tasks/$inboxTaskId";
import { aScoreOverview } from "#/core/gamification/testing/score";

// Under the DOM the tests run in a response hides its Set-Cookie, so the
// score is checked where its cookie is made.
vi.mock("#/core/gamification/scores.server", async (importOriginal) => {
  const actual =
    await importOriginal<typeof import("#/core/gamification/scores.server")>();
  return { ...actual, saveScoreAction: vi.fn(actual.saveScoreAction) };
});
vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/big-plans/3/inbox-tasks/40";
const PARAMS = { id: "3", inboxTaskId: "40" };
const BIG_PLAN = "/app/workspace/apps/big-plans/3";

afterEach(() => {
  vi.useRealTimers();
});

describe("the big plan's task page", () => {
  it("loads the task", async () => {
    apiClient.inboxTasks.inboxTaskLoad.mockResolvedValue({
      inbox_task: { ref_id: "40" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      bigPlanId: "3",
      info: { inbox_task: { ref_id: "40" } },
    });
  });

  it("is not found for a task that is not there", async () => {
    apiClient.inboxTasks.inboxTaskLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("saves one row, changing only its fields, and stays on the task", async () => {
    apiClient.inboxTasks.inboxTaskUpdate.mockResolvedValue({
      updated_inbox_task: { ref_id: "40" },
    } as never);

    const result = await page.action(
      actionArgs(
        PATH,
        { intent: "row", row: "difficulty", difficulty: Difficulty.HARD },
        PARAMS,
      ),
    );

    expect(apiClient.inboxTasks.inboxTaskUpdate).toHaveBeenCalledWith(
      expect.objectContaining({
        ref_id: "40",
        name: { should_change: false },
        difficulty: { should_change: true, value: Difficulty.HARD },
      }),
    );
    expect(result).toEqual({
      theType: "no-error-some-data",
      data: { updated_inbox_task: { ref_id: "40" } },
    });
  });

  it("hands on the score the user earned", async () => {
    vi.mocked(saveScoreAction).mockClear();
    apiClient.inboxTasks.inboxTaskUpdate.mockResolvedValue({
      record_score_result: {
        latest_task_score: 3,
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

    expect(saveScoreAction).toHaveBeenCalledWith(
      expect.objectContaining({ latest_task_score: 3 }),
      expect.objectContaining({ has_new_any_task_day: true }),
    );
    expect(result).toMatchObject({ type: "DataWithResponseInit" });
  });

  it("says what the WebAPI refused", async () => {
    apiClient.inboxTasks.inboxTaskUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("due_date", "Past the plan")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          { intent: "row", row: "dates", dueDate: "2030-01-01" },
          PARAMS,
        ),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the big plan's task page's revalidation", () => {
  const after = (formAction: string) => {
    const formData = new FormData();
    formData.set("intent", "row");
    const url = new URL(PATH, "http://localhost");
    return page.shouldRevalidate!({
      currentUrl: url,
      nextUrl: url,
      currentParams: PARAMS,
      nextParams: PARAMS,
      formMethod: "POST",
      formAction,
      formData,
      defaultShouldRevalidate: true,
    } as never);
  };

  it("does not load the task again after one of its rows", () => {
    expect(after(PATH)).toBe(false);
  });

  it("loads it after a post elsewhere", () => {
    expect(after(BIG_PLAN)).toBe(true);
  });
});

describe("the big plan's task page, shown", () => {
  const PATTERN = "/app/workspace/apps/big-plans/:id/inbox-tasks/:inboxTaskId";

  function show(task: object = {}) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        bigPlanId: "3",
        info: {
          inbox_task: anInboxTask("40", {
            owner: "BigPlan:std:3" as EntityLink,
            ...task,
          }),
          big_plan: aBigPlan("3", "Marathon"),
          time_plan: null,
        },
      },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("shows the task, under its big plan, with no Save", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveValue("Task 40");
    expect(screen.getByDisplayValue("Marathon")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    await user.clear(name);
    await user.type(name, "Pack the bags{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Pack the bags" });
  });

  it("moves the task on from its status", async () => {
    const { user, posts } = show({ status: InboxTaskStatus.IN_PROGRESS });

    await user.click(await screen.findByRole("button", { name: "Stop" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "status",
        status: InboxTaskStatus.NOT_STARTED,
      });
  });

  it("puts it off by a day, keeping the days between its dates", async () => {
    const { user, posts } = show({
      actionable_date: "2026-06-01",
      due_date: "2026-06-04",
    });

    await user.click(await screen.findByRole("button", { name: "+1d" }));

    await expect.poll(() => posts.last()?.row).toBe("dates");
    const { actionableDate, dueDate } = posts.last()!;
    expect(
      (Date.parse(dueDate as string) - Date.parse(actionableDate as string)) /
        86_400_000,
    ).toBe(3);
  });

  it("changes nothing of an archived task", async () => {
    show({ archived: true });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
    expect(screen.getByRole("button", { name: "Mark Done" })).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find inbox task #40!",
    error: "There was an error loading inbox task #40! Please try again!",
  });
});
