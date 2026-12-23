// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import {
  expectPost,
  locationOf,
  withSummaries,
} from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { action, loader } from "#/core/apps/time_plans/routes/time-plans/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/new";
const FORM = {
  rightNow: "2026-06-15",
  period: RecurringTaskPeriod.WEEKLY,
  questionRefIds: "q1,q2",
  aspectRefIds: "1,2",
  chapterRefIds: "",
  goalRefIds: "g",
  includeAspects: "on",
};

describe("the new time plan page", () => {
  it("loads the life plan, the questions and what goes in the note", async () => {
    withSummaries([], { aspects: [{ ref_id: "1" }] });
    apiClient.timePlans.timePlanQuestionFind.mockResolvedValue({
      questions: [{ ref_id: "q1" }],
      order_of_questions: {},
    } as never);
    apiClient.timePlans.timePlanLoadSettings.mockResolvedValue({
      include_aspects_in_note: true,
      include_goals_in_note: false,
    } as never);

    expect(await loader(loaderArgs(PATH))).toMatchObject({
      lifePlan: undefined,
      allAspects: [{ ref_id: "1" }],
      questions: [{ ref_id: "q1" }],
      includeAspectsInNote: true,
      includeGoalsInNote: false,
    });
  });

  it("makes the time plan with what it is about and opens it", async () => {
    await expectPost(action, {
      path: PATH,
      form: FORM,
      calls: "timePlans.timePlanCreate",
      with: {
        right_now: "2026-06-15",
        period: RecurringTaskPeriod.WEEKLY,
        question_ref_ids: ["q1", "q2"],
        aspect_ref_ids: ["1", "2"],
        chapter_ref_ids: undefined,
        goal_ref_ids: ["g"],
        include_aspects: true,
        include_goals: false,
      },
      returns: { new_time_plan: { ref_id: "tp" } },
      to: "/app/workspace/apps/time-plans/tp",
    });
  });

  it("asks no questions when none are picked", async () => {
    await expectPost(action, {
      path: PATH,
      form: { ...FORM, questionRefIds: "" },
      calls: "timePlans.timePlanCreate",
      with: expect.objectContaining({ question_ref_ids: [] }),
      returns: { new_time_plan: { ref_id: "tp" } },
      to: "/app/workspace/apps/time-plans/tp",
    });
  });

  it("comes back to make another", async () => {
    apiClient.timePlans.timePlanCreate.mockResolvedValue({
      new_time_plan: { ref_id: "tp" },
    } as never);

    const result = await action(
      actionArgs(PATH, { ...FORM, intent: CREATE_AND_ANOTHER_INTENT }),
    );

    expect(locationOf(result)).toMatch(/time-plans\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanCreate.mockRejectedValue(
      makeApiError(
        409,
        validationErrorBody("body", "Time plan already exists"),
      ),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
