// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/time_plans/routes/time-plans/questions";
import { makeIntent } from "#/core/infra/intent";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/questions";

describe("the time plan questions page", () => {
  it("loads the questions in their order", async () => {
    apiClient.timePlans.timePlanQuestionFind.mockResolvedValue({
      questions: [{ ref_id: "q" }],
      order_of_questions: { [RecurringTaskPeriod.WEEKLY]: ["q"] },
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({
      questions: [{ ref_id: "q" }],
      orderOfQuestions: { [RecurringTaskPeriod.WEEKLY]: ["q"] },
    });
  });

  it("puts a period's questions in a new order", async () => {
    await expectPost(action, {
      path: PATH,
      form: {
        intent: makeIntent("reorder", {
          period: RecurringTaskPeriod.WEEKLY,
          newOrderOfQuestions: ["q2", "q1"],
        }),
      },
      calls: "timePlans.timePlanQuestionReorder",
      with: {
        period: RecurringTaskPeriod.WEEKLY,
        order_of_questions: ["q2", "q1"],
      },
      to: PATH,
    });
  });

  it("does not reorder without the order", async () => {
    await expect(
      action(
        actionArgs(PATH, {
          intent: makeIntent("reorder", { period: RecurringTaskPeriod.WEEKLY }),
        }),
      ),
    ).rejects.toThrow("Missing required arguments!");
  });
});
