// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { BigPlanStatus, Difficulty, Eisen } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { aScoreOverview } from "#/core/gamification/testing/score";
import { action } from "#/core/apps/time_plans/routes/time-plans/mutations/update-big-plan";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/mutations/update-big-plan";

const FORM = {
  refId: "b",
  name: "Move",
  status: BigPlanStatus.IN_PROGRESS,
  eisen: Eisen.IMPORTANT,
  difficulty: Difficulty.HARD,
};

describe("changing a big plan from a time plan", () => {
  it("saves the big plan with its aspect, dates and dependencies", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: {
          ...FORM,
          aspect: "2",
          chapter: "",
          goal: "g",
          isKey: "on",
          actionableDate: "2026-06-01",
          dueDate: "2026-07-01",
          dependencyRefIds: " c , d ,,",
        },
        calls: "bigPlans.bigPlanUpdate",
        with: {
          ref_id: "b",
          name: { should_change: true, value: "Move" },
          status: { should_change: true, value: BigPlanStatus.IN_PROGRESS },
          aspect_ref_id: { should_change: true, value: "2" },
          chapter_ref_id: { should_change: true, value: null },
          goal_ref_id: { should_change: true, value: "g" },
          is_key: { should_change: true, value: true },
          eisen: { should_change: true, value: Eisen.IMPORTANT },
          difficulty: { should_change: true, value: Difficulty.HARD },
          actionable_date: { should_change: true, value: "2026-06-01" },
          due_date: { should_change: true, value: "2026-07-01" },
          dependency_ref_ids: { should_change: true, value: ["c", "d"] },
          schedulability: { should_change: false },
          scheduling_event_duration_mins: { should_change: false },
          scheduling_event_count: { should_change: false },
        },
        returns: { updated_big_plan: { ref_id: "b" }, updated_inbox_tasks: [] },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: { updated_big_plan: { ref_id: "b" }, updated_inbox_tasks: [] },
    });
  });

  it("leaves the life plan and clears the dates when they are not sent", async () => {
    await expectPost(action, {
      path: PATH,
      form: FORM,
      calls: "bigPlans.bigPlanUpdate",
      with: expect.objectContaining({
        aspect_ref_id: { should_change: false },
        chapter_ref_id: { should_change: false },
        goal_ref_id: { should_change: false },
        is_key: { should_change: true, value: false },
        actionable_date: { should_change: true, value: null },
        due_date: { should_change: true, value: null },
        dependency_ref_ids: { should_change: true, value: [] },
      }),
      to: null,
    });
  });

  it("hands over the score the change earned", async () => {
    apiClient.bigPlans.bigPlanUpdate.mockResolvedValue({
      record_score_result: {
        latest_task_score: 5,
        has_lucky_puppy_bonus: false,
        score_overview: aScoreOverview(),
      },
    } as never);

    const result = (await action(actionArgs(PATH, FORM))) as {
      init: ResponseInit;
      data: unknown;
    };

    expect(result.data).toMatchObject({ theType: "no-error-some-data" });
    expect(new Headers(result.init.headers).get("Set-Cookie")).toMatch(
      /score/iu,
    );
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.bigPlans.bigPlanUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Not allowed")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
