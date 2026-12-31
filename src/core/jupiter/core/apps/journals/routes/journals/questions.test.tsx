import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost } from "#/core/testing/route-cases";
import { aJournalQuestion } from "#/core/apps/journals/testing/journal";
import * as page from "#/core/apps/journals/routes/journals/questions";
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

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      questions: [{ ref_id: "q1" }],
      orderOfQuestions: { daily: ["q1"] },
    });
  });

  it("puts a period's questions in a new order", async () => {
    await expectPost(page.action, {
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
      page.action(actionArgs(PATH, { intent: "reorder" })),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("refuses an intent it does not know", async () => {
    await expect(
      page.action(actionArgs(PATH, { intent: "shuffle" })),
    ).rejects.toMatchObject({ status: 400 });
  });
});

describe("the journal questions page, shown", () => {
  it("lists the questions by period, longest first, and reorders them", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: {
        questions: [
          aJournalQuestion("w1", "Best moment?"),
          aJournalQuestion("y1", "Best year?", RecurringTaskPeriod.YEARLY),
        ],
        orderOfQuestions: {},
      },
      action: posts.action,
    });

    const dividers = await screen.findAllByText(/ Questions$/u);
    expect(dividers.map((divider) => divider.textContent)).toEqual([
      "Yearly Questions",
      "Weekly Questions",
    ]);
    await user.click(
      screen.getByRole("button", { name: "Move Best moment? up" }),
    );

    await expect.poll(() => posts.last()?.intent).toMatch(/^reorder:/u);
  });

  it("says to add one when there are none", async () => {
    renderRoute(page, {
      path: PATH,
      loaderData: { questions: [], orderOfQuestions: {} },
    });

    expect(
      await screen.findByText(
        "There are no standard journal questions yet. Add one and it'll show up here, grouped by period.",
      ),
    ).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    notFound: "Could not find the journal questions!",
    error:
      "There was an error loading the journal questions! Please try again!",
  });
});
