// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";
import { Eisen, InboxTaskStatus } from "@jupiter/webapi-client";
import { aScoreOverview } from "@jupiter/core/gamification/testing/score";

import { action } from "~/routes/app/workspace/core/inbox-tasks/update-status-and-eisen";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/core/inbox-tasks/update-status-and-eisen";
const UNCHANGED = {
  name: { should_change: false },
  is_key: { should_change: false },
  difficulty: { should_change: false },
  actionable_date: { should_change: false },
  due_date: { should_change: false },
};

describe("moving an inbox task on a board", () => {
  it("changes its status and its Eisenhower box, and gives back the task", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: {
          id: "t",
          status: InboxTaskStatus.IN_PROGRESS,
          eisen: Eisen.URGENT,
        },
        calls: "inboxTasks.inboxTaskUpdate",
        with: {
          ref_id: "t",
          ...UNCHANGED,
          status: { should_change: true, value: InboxTaskStatus.IN_PROGRESS },
          eisen: { should_change: true, value: Eisen.URGENT },
        },
        returns: {
          updated_inbox_task: { ref_id: "t" },
          updated_big_plan_stats: { big_plan_ref_id: "b" },
        },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: {
        updated_inbox_task: { ref_id: "t" },
        updated_big_plan_stats: { big_plan_ref_id: "b" },
      },
    });
  });

  it.each([undefined, "no-go"])(
    "leaves the box alone when the form says %s",
    async (eisen) => {
      const result = await expectPost(action, {
        path: PATH,
        form:
          eisen === undefined
            ? { id: "t", status: InboxTaskStatus.DONE }
            : { id: "t", status: InboxTaskStatus.DONE, eisen },
        calls: "inboxTasks.inboxTaskUpdate",
        with: expect.objectContaining({ eisen: { should_change: false } }),
        returns: { updated_inbox_task: { ref_id: "t" } },
        to: null,
      });

      expect(result).toMatchObject({
        data: { updated_big_plan_stats: null },
      });
    },
  );

  it("hands the score the task earned to the page in a cookie", async () => {
    apiClient.inboxTasks.inboxTaskUpdate.mockResolvedValue({
      updated_inbox_task: { ref_id: "t" },
      record_score_result: {
        latest_task_score: 1,
        has_lucky_puppy_bonus: false,
        score_overview: aScoreOverview(),
      },
    } as never);

    const result = (await action(
      actionArgs(PATH, { id: "t", status: InboxTaskStatus.DONE }),
    )) as unknown as { init: ResponseInit; data: unknown };

    expect(new Headers(result.init.headers).get("Set-Cookie")).toMatch(
      /score/iu,
    );
    expect(result.data).toMatchObject({
      data: { updated_inbox_task: { ref_id: "t" } },
    });
  });

  it("refuses a status it does not know", async () => {
    await expect(
      action(actionArgs(PATH, { id: "t", status: "lost" })),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.inboxTasks.inboxTaskUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("status", "Not allowed")),
    );

    expect(
      await action(actionArgs(PATH, { id: "t", status: InboxTaskStatus.DONE })),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
