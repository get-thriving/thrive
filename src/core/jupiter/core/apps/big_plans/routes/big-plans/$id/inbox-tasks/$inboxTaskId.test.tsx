// @vitest-environment node
import { afterEach, describe, expect, it, vi } from "vitest";
import { Difficulty, Eisen, InboxTaskStatus } from "@jupiter/webapi-client";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/big_plans/routes/big-plans/$id/inbox-tasks/$inboxTaskId";
import { aScoreOverview } from "#/core/gamification/testing/score";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/big-plans/3/inbox-tasks/40";
const PARAMS = { id: "3", inboxTaskId: "40" };
const BIG_PLAN = "/app/workspace/apps/big-plans/3";

const FIELDS = {
  name: "Pack",
  status: InboxTaskStatus.NOT_STARTED,
  eisen: Eisen.REGULAR,
  difficulty: Difficulty.EASY,
};

afterEach(() => {
  vi.useRealTimers();
});

describe("the big plan's task page", () => {
  it("loads the task", async () => {
    apiClient.inboxTasks.inboxTaskLoad.mockResolvedValue({
      inbox_task: { ref_id: "40" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      bigPlanId: "3",
      info: { inbox_task: { ref_id: "40" } },
    });
  });

  it("is not found for a task that is not there", async () => {
    apiClient.inboxTasks.inboxTaskLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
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
    ["update", InboxTaskStatus.NOT_STARTED],
  ])("%s sets the status to %s", async (intent, status) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent, ...FIELDS, dueDate: "2026-06-20" },
      calls: "inboxTasks.inboxTaskUpdate",
      with: {
        ref_id: "40",
        name: { should_change: true, value: "Pack" },
        status: { should_change: true, value: status },
        is_key: { should_change: true, value: false },
        eisen: { should_change: true, value: Eisen.REGULAR },
        difficulty: { should_change: true, value: Difficulty.EASY },
        actionable_date: { should_change: true, value: undefined },
        due_date: { should_change: true, value: "2026-06-20" },
      },
      to: BIG_PLAN,
    });
  });

  it("hands on the score the user earned", async () => {
    const result = await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "mark-done", ...FIELDS },
      calls: "inboxTasks.inboxTaskUpdate",
      with: expect.anything(),
      returns: {
        record_score_result: {
          latest_task_score: 1,
          has_lucky_puppy_bonus: true,
          score_overview: aScoreOverview(),
        },
      },
      to: BIG_PLAN,
    });

    expect((result as Response).headers.get("Set-Cookie")).toBeTruthy();
  });

  it.each([
    ["delay-1-day", "2026-06-16", "2026-06-19"],
    ["delay-1-week", "2026-06-22", "2026-06-25"],
    ["delay-1-month", "2026-07-15", "2026-07-18"],
  ])(
    "%s moves only the dates, keeping the gap between them",
    async (intent, actionable, due) => {
      vi.useFakeTimers({ toFake: ["Date"] });
      vi.setSystemTime(new Date(2026, 5, 15, 10));

      await expectPost(action, {
        path: PATH,
        params: PARAMS,
        form: {
          intent,
          ...FIELDS,
          actionableDate: "2026-06-01",
          dueDate: "2026-06-04",
        },
        calls: "inboxTasks.inboxTaskUpdate",
        with: {
          ref_id: "40",
          name: { should_change: false },
          status: { should_change: false },
          is_key: { should_change: false },
          eisen: { should_change: false },
          difficulty: { should_change: false },
          actionable_date: { should_change: true, value: actionable },
          due_date: { should_change: true, value: due },
        },
        to: BIG_PLAN,
      });
    },
  );

  it("makes the new actionable date the due date when there was none", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date(2026, 5, 15, 10));

    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "delay-1-day", ...FIELDS, dueDate: "2026-06-04" },
      calls: "inboxTasks.inboxTaskUpdate",
      with: expect.objectContaining({
        actionable_date: { should_change: true, value: "2026-06-16" },
        due_date: { should_change: true, value: "2026-06-16" },
      }),
      to: BIG_PLAN,
    });
  });
});
