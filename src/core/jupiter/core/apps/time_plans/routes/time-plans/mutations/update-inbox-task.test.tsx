// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { Difficulty, Eisen, InboxTaskStatus } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { aScoreOverview } from "#/core/gamification/testing/score";
import { action } from "#/core/apps/time_plans/routes/time-plans/mutations/update-inbox-task";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/mutations/update-inbox-task";

const FORM = {
  refId: "i",
  name: "Pack",
  status: InboxTaskStatus.DONE,
  isKey: "on",
  eisen: Eisen.IMPORTANT,
  difficulty: Difficulty.HARD,
  actionableDate: "2026-06-01",
};

describe("changing a task from a time plan", () => {
  it("saves every field of a todo's task", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: { ...FORM, namespace: "TodoTask:std" },
        calls: "inboxTasks.inboxTaskUpdate",
        with: {
          ref_id: "i",
          name: { should_change: true, value: "Pack" },
          status: { should_change: true, value: InboxTaskStatus.DONE },
          is_key: { should_change: true, value: true },
          eisen: { should_change: true, value: Eisen.IMPORTANT },
          difficulty: { should_change: true, value: Difficulty.HARD },
          actionable_date: { should_change: true, value: "2026-06-01" },
          due_date: { should_change: true, value: undefined },
        },
        returns: { updated_inbox_task: { ref_id: "i" } },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: {
        updated_inbox_task: { ref_id: "i" },
        updated_big_plan_stats: null,
      },
    });
  });

  it("leaves what a habit sets on its task", async () => {
    await expectPost(action, {
      path: PATH,
      form: { ...FORM, namespace: "Habit:std" },
      calls: "inboxTasks.inboxTaskUpdate",
      with: expect.objectContaining({
        name: { should_change: false },
        status: { should_change: true, value: InboxTaskStatus.DONE },
        is_key: { should_change: false },
        eisen: { should_change: false },
        difficulty: { should_change: false },
        actionable_date: { should_change: true, value: "2026-06-01" },
      }),
      to: null,
    });
  });

  it("hands over the score the change earned", async () => {
    apiClient.inboxTasks.inboxTaskUpdate.mockResolvedValue({
      record_score_result: {
        latest_task_score: 5,
        has_lucky_puppy_bonus: false,
        score_overview: aScoreOverview(),
      },
    } as never);

    const result = (await action(
      actionArgs(PATH, { ...FORM, namespace: "TodoTask:std" }),
    )) as {
      init: ResponseInit;
      data: unknown;
    };

    expect(result.data).toMatchObject({ theType: "no-error-some-data" });
    expect(new Headers(result.init.headers).get("Set-Cookie")).toMatch(
      /score/iu,
    );
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.inboxTasks.inboxTaskUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Not allowed")),
    );

    expect(
      await action(actionArgs(PATH, { ...FORM, namespace: "TodoTask:std" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
