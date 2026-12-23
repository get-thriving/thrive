// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { action } from "#/core/apps/time_plans/routes/time-plans/questions/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/questions/new";
const FORM = { name: "What went well?", period: RecurringTaskPeriod.WEEKLY };

describe("the new time plan question page", () => {
  it("makes the question and opens it", async () => {
    await expectPost(action, {
      path: PATH,
      form: FORM,
      calls: "timePlans.timePlanQuestionCreate",
      with: { name: "What went well?", period: RecurringTaskPeriod.WEEKLY },
      returns: { new_time_plan_question: { ref_id: "q" } },
      to: "/app/workspace/apps/time-plans/questions/q",
    });
  });

  it("comes back to make another", async () => {
    apiClient.timePlans.timePlanQuestionCreate.mockResolvedValue({
      new_time_plan_question: { ref_id: "q" },
    } as never);

    const result = await action(
      actionArgs(PATH, { ...FORM, intent: CREATE_AND_ANOTHER_INTENT }),
    );

    expect(locationOf(result)).toMatch(/questions\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanQuestionCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
