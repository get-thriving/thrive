// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { Difficulty, Eisen } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import {
  action,
  loader,
} from "#/core/apps/big_plans/routes/big-plans/$id/inbox-tasks/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/big-plans/3/inbox-tasks/new";
const PARAMS = { id: "3" };
const FORM = {
  name: "Pack",
  eisen: Eisen.REGULAR,
  difficulty: Difficulty.EASY,
};

describe("the new task of a big plan page", () => {
  it("loads the big plan", async () => {
    apiClient.bigPlans.bigPlanLoad.mockResolvedValue({
      big_plan: { ref_id: "3" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      bigPlan: { ref_id: "3" },
      timePlan: null,
    });
  });

  it("adds the task to the big plan and opens it", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: FORM,
      calls: "bigPlans.bigPlanCreateInboxTask",
      with: expect.objectContaining({ big_plan_ref_id: "3", name: "Pack" }),
      returns: { new_inbox_task: { ref_id: "40" } },
      to: "/app/workspace/apps/big-plans/3/inbox-tasks/40",
    });
  });

  it("comes back to add another", async () => {
    apiClient.bigPlans.bigPlanCreateInboxTask.mockResolvedValue({
      new_inbox_task: { ref_id: "40" },
    } as never);

    const result = await action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }, PARAMS),
    );

    expect(locationOf(result)).toMatch(/inbox-tasks\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.bigPlans.bigPlanCreateInboxTask.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await action(actionArgs(PATH, FORM, PARAMS))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
