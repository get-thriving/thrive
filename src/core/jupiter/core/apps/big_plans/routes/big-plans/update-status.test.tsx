// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { BigPlanStatus } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { action } from "#/core/apps/big_plans/routes/big-plans/update-status";
import { aScoreOverview } from "#/core/gamification/testing/score";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/big-plans/update-status";

describe("the action that moves a big plan to a status", () => {
  it("changes only the status", async () => {
    apiClient.bigPlans.bigPlanUpdate.mockResolvedValue({} as never);

    const result = await action(
      actionArgs(PATH, { id: "3", status: BigPlanStatus.IN_PROGRESS }),
    );

    expect(apiClient.bigPlans.bigPlanUpdate).toHaveBeenCalledWith(
      expect.objectContaining({
        ref_id: "3",
        name: { should_change: false },
        status: { should_change: true, value: BigPlanStatus.IN_PROGRESS },
        due_date: { should_change: false },
        schedulability: { should_change: false },
      }),
    );
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("hands on the score the user earned", async () => {
    apiClient.bigPlans.bigPlanUpdate.mockResolvedValue({
      record_score_result: {
        latest_task_score: 5,
        has_lucky_puppy_bonus: false,
        score_overview: aScoreOverview(),
      },
    } as never);

    const result = (await action(
      actionArgs(PATH, { id: "3", status: BigPlanStatus.DONE }),
    )) as { init: ResponseInit; data: unknown };

    expect(result.data).toEqual({ theType: "no-error-no-data" });
    expect(new Headers(result.init.headers).get("Set-Cookie")).toMatch(
      /score/iu,
    );
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.bigPlans.bigPlanUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("status", "Not allowed")),
    );

    expect(
      await action(actionArgs(PATH, { id: "3", status: BigPlanStatus.DONE })),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
