// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action } from "#/core/apps/time_plans/routes/time-plans/mutations/archive-activity";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/mutations/archive-activity";

describe("archiving an activity from a time plan", () => {
  it("archives the activity and gives back what it archived", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: { refId: "7" },
        calls: "timePlans.timePlanActivityArchive",
        with: { ref_id: "7" },
        returns: { archived_time_plan_activities: [{ ref_id: "7" }] },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: { archived_time_plan_activities: [{ ref_id: "7" }] },
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanActivityArchive.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Not allowed")),
    );

    expect(await action(actionArgs(PATH, { refId: "7" }))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
