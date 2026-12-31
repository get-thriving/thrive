// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action } from "#/core/apps/time_plans/routes/time-plans/mutations/remove-activity";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/mutations/remove-activity";

describe("removing an activity from a time plan", () => {
  it("removes the activity and gives back what it removed", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: { refId: "7" },
        calls: "timePlans.timePlanActivityRemove",
        with: { ref_id: "7" },
        returns: { removed_time_plan_activity_ref_ids: ["7", "8"] },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: { removed_time_plan_activity_ref_ids: ["7", "8"] },
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanActivityRemove.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Not allowed")),
    );

    expect(await action(actionArgs(PATH, { refId: "7" }))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
