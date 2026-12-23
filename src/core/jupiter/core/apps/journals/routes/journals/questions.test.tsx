// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action, loader } from "#/core/apps/journals/routes/journals/questions";
import { makeIntent } from "#/core/infra/intent";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/journals/questions";

describe("the journal questions page", () => {
  it("loads the questions and their order", async () => {
    apiClient.journals.journalQuestionFind.mockResolvedValue({
      questions: [{ ref_id: "q1" }],
      order_of_questions: { daily: ["q1"] },
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({
      questions: [{ ref_id: "q1" }],
      orderOfQuestions: { daily: ["q1"] },
    });
  });

  it("puts a period's questions in a new order", async () => {
    await expectPost(action, {
      path: PATH,
      form: {
        intent: makeIntent("reorder", {
          period: RecurringTaskPeriod.DAILY,
          newOrderOfQuestions: ["q2", "q1"],
        }),
      },
      calls: "journals.journalQuestionReorder",
      with: {
        period: RecurringTaskPeriod.DAILY,
        order_of_questions: ["q2", "q1"],
      },
      to: PATH,
    });
  });

  it("refuses to reorder without the order", async () => {
    await expect(
      action(actionArgs(PATH, { intent: "reorder" })),
    ).rejects.toThrow("Missing required arguments!");
  });

  it("refuses an intent it does not know", async () => {
    await expect(
      action(actionArgs(PATH, { intent: "shuffle" })),
    ).rejects.toMatchObject({ status: 500 });
  });
});
