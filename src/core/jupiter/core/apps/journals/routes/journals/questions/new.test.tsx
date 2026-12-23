// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { action } from "#/core/apps/journals/routes/journals/questions/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/journals/questions/new";
const FORM = { name: "What went well?", period: RecurringTaskPeriod.DAILY };

describe("the new journal question page", () => {
  it("makes the question and opens it", async () => {
    await expectPost(action, {
      path: PATH,
      form: FORM,
      calls: "journals.journalQuestionCreate",
      with: { name: "What went well?", period: RecurringTaskPeriod.DAILY },
      returns: { new_journal_question: { ref_id: "q1" } },
      to: "/app/workspace/apps/journals/questions/q1",
    });
  });

  it("comes back to make another", async () => {
    apiClient.journals.journalQuestionCreate.mockResolvedValue({
      new_journal_question: { ref_id: "q1" },
    } as never);

    const result = await action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }),
    );

    expect(locationOf(result)).toMatch(/questions\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.journals.journalQuestionCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
