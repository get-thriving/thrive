// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/time_plans/routes/time-plans/questions/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/questions/q";
const PARAMS = { id: "q" };

describe("the time plan question page", () => {
  it("loads the question", async () => {
    apiClient.timePlans.timePlanQuestionLoad.mockResolvedValue({
      time_plan_question: { ref_id: "q" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      timePlanQuestion: { ref_id: "q" },
    });
  });

  it("is not found for a question that is not there", async () => {
    apiClient.timePlans.timePlanQuestionLoad.mockRejectedValue(
      makeApiError(404),
    );

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("renames the question", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "What went badly?" },
      calls: "timePlans.timePlanQuestionUpdate",
      with: {
        ref_id: "q",
        name: { should_change: true, value: "What went badly?" },
      },
      to: PATH,
    });
  });

  it("archives the question and goes back to the list", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "archive" },
      calls: "timePlans.timePlanQuestionArchive",
      with: { ref_id: "q" },
      to: "/app/workspace/apps/time-plans/questions",
    });
  });

  it("removes the question and goes back to the list", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "remove" },
      calls: "timePlans.timePlanQuestionRemove",
      with: { ref_id: "q" },
      to: "/app/workspace/apps/time-plans/questions",
    });
  });
});
