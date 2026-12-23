// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import {
  expectPost,
  locationOf,
  withSummaries,
} from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import {
  action,
  loader,
} from "#/core/apps/life_plan/routes/life-plan/goals/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/life-plan/goals/new";
const FORM = {
  name: "Run a marathon",
  aspect: "2",
};

describe("the new goal page", () => {
  it("loads the aspects to put it under", async () => {
    withSummaries([], {
      root_aspect: { ref_id: "1" },
      aspects: [{ ref_id: "1" }, { ref_id: "2" }],
    });

    expect(await loader(loaderArgs(PATH))).toMatchObject({
      allAspects: [{ ref_id: "1" }, { ref_id: "2" }],
    });
  });

  it("makes the goal and opens it", async () => {
    await expectPost(action, {
      path: PATH,
      form: FORM,
      calls: "lifePlan.goalCreate",
      with: {
        name: "Run a marathon",
        aspect_ref_id: "2",
        parent_goal_ref_id: null,
      },
      returns: { new_goal: { ref_id: "9" } },
      to: "/app/workspace/apps/life-plan/goals/9",
    });
  });

  it("comes back to make another", async () => {
    apiClient.lifePlan.goalCreate.mockResolvedValue({
      new_goal: { ref_id: "9" },
    } as never);

    const result = await action(
      actionArgs(PATH, { ...FORM, intent: CREATE_AND_ANOTHER_INTENT }),
    );

    expect(locationOf(result)).toMatch(/goals\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.lifePlan.goalCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
