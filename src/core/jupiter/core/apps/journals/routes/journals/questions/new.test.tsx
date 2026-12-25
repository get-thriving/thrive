import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import * as page from "#/core/apps/journals/routes/journals/questions/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/journals/questions/new";
const FORM = { name: "What went well?", period: RecurringTaskPeriod.DAILY };

describe("the new journal question page", () => {
  it("makes the question and opens it", async () => {
    await expectPost(page.action, {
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

    const result = await page.action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }),
    );

    expect(locationOf(result)).toMatch(/questions\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.journals.journalQuestionCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await page.action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the new journal question page, shown", () => {
  it("posts the question to add", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: {},
      action: posts.action,
    });

    await user.type(await screen.findByLabelText("Name"), "Best moment?");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create", name: "Best moment?" });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error:
      "There was an error creating the journal question! Please try again!",
  });
});
