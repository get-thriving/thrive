// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  TimePlanActivityFeasability,
  TimePlanActivityKind,
} from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action } from "#/core/apps/time_plans/routes/time-plans/mutations/update-activity";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/mutations/update-activity";

describe("changing an activity of a time plan", () => {
  it("saves its kind and feasability", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: {
          refId: "7",
          kind: TimePlanActivityKind.MAKE_PROGRESS,
          feasability: TimePlanActivityFeasability.STRETCH,
        },
        calls: "timePlans.timePlanActivityUpdate",
        with: {
          ref_id: "7",
          kind: {
            should_change: true,
            value: TimePlanActivityKind.MAKE_PROGRESS,
          },
          feasability: {
            should_change: true,
            value: TimePlanActivityFeasability.STRETCH,
          },
        },
        returns: { updated_time_plan_activity: { ref_id: "7" } },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: { updated_time_plan_activity: { ref_id: "7" } },
    });
  });

  it.each([
    ["kind", TimePlanActivityKind.FINISH],
    ["feasability", TimePlanActivityFeasability.NICE_TO_HAVE],
  ])("changes only the %s a row sends", async (field, value) => {
    await expectPost(action, {
      path: PATH,
      form: { intent: "row", row: field, refId: "7", [field]: value },
      calls: "timePlans.timePlanActivityUpdate",
      with: {
        ref_id: "7",
        kind:
          field === "kind"
            ? { should_change: true, value }
            : { should_change: false },
        feasability:
          field === "feasability"
            ? { should_change: true, value }
            : { should_change: false },
      },
      returns: { updated_time_plan_activity: { ref_id: "7" } },
      to: null,
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanActivityUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Not allowed")),
    );

    expect(
      await action(
        actionArgs(PATH, {
          refId: "7",
          kind: TimePlanActivityKind.FINISH,
          feasability: TimePlanActivityFeasability.MUST_DO,
        }),
      ),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
