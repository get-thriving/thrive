// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { Difficulty, Eisen } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import {
  expectPost,
  locationOf,
  withSummaries,
} from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { action, loader } from "#/core/apps/big_plans/routes/big-plans/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/big-plans/new";
const FORM = {
  name: "Move house",
  eisen: Eisen.IMPORTANT,
  difficulty: Difficulty.HARD,
};

describe("the new big plan page", () => {
  it("loads the life plan and the other big plans", async () => {
    withSummaries([], { big_plans: [{ ref_id: "2" }] });

    expect(await loader(loaderArgs(PATH))).toMatchObject({
      allBigPlans: [{ ref_id: "2" }],
      timePlan: null,
    });
  });

  it("makes the big plan and opens it", async () => {
    await expectPost(action, {
      path: PATH,
      form: FORM,
      calls: "bigPlans.bigPlanCreate",
      with: expect.objectContaining({ name: "Move house" }),
      returns: { new_big_plan: { ref_id: "3" } },
      to: "/app/workspace/apps/big-plans/3",
    });
  });

  it("comes back to make another", async () => {
    apiClient.bigPlans.bigPlanCreate.mockResolvedValue({
      new_big_plan: { ref_id: "3" },
    } as never);

    const result = await action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }),
    );

    expect(locationOf(result)).toMatch(/big-plans\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.bigPlans.bigPlanCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
