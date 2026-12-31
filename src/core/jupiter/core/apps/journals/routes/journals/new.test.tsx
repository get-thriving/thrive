import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost, locationOf } from "#/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { aJournalQuestion } from "#/core/apps/journals/testing/journal";
import * as page from "#/core/apps/journals/routes/journals/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/journals/new";

describe("the new journal page", () => {
  it("loads the questions and what the note includes", async () => {
    apiClient.journals.journalQuestionFind.mockResolvedValue({
      questions: [{ ref_id: "q1" }],
      order_of_questions: { daily: ["q1"] },
    } as never);
    apiClient.journals.journalLoadSettings.mockResolvedValue({
      include_aspects_in_note: true,
      include_goals_in_note: false,
    } as never);

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      questions: [{ ref_id: "q1" }],
      orderOfQuestions: { daily: ["q1"] },
      includeAspectsInNote: true,
      includeGoalsInNote: false,
    });
  });

  it("makes the journal with the questions picked and opens it", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: {
        rightNow: "2026-06-15",
        period: RecurringTaskPeriod.WEEKLY,
        questionRefIds: "q1,q2",
        includeAspects: "on",
      },
      calls: "journals.journalCreate",
      with: {
        right_now: "2026-06-15",
        period: RecurringTaskPeriod.WEEKLY,
        question_ref_ids: ["q1", "q2"],
        include_aspects: true,
        include_goals: false,
      },
      returns: { new_journal: { ref_id: "1" } },
      to: "/app/workspace/apps/journals/1",
    });
  });

  it("asks no questions when none are picked", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: {
        rightNow: "2026-06-15",
        period: RecurringTaskPeriod.DAILY,
        questionRefIds: "",
      },
      calls: "journals.journalCreate",
      with: expect.objectContaining({ question_ref_ids: [] }),
      returns: { new_journal: { ref_id: "1" } },
      to: "/app/workspace/apps/journals/1",
    });
  });

  it("comes back to make another", async () => {
    apiClient.journals.journalCreate.mockResolvedValue({
      new_journal: { ref_id: "1" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, {
        intent: CREATE_AND_ANOTHER_INTENT,
        rightNow: "2026-06-15",
        period: RecurringTaskPeriod.DAILY,
        questionRefIds: "",
      }),
    );

    expect(locationOf(result)).toMatch(/journals\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.journals.journalCreate.mockRejectedValue(
      makeApiError(409, validationErrorBody(null, "Already a journal")),
    );

    expect(
      await page.action(
        actionArgs(PATH, {
          rightNow: "2026-06-15",
          period: RecurringTaskPeriod.DAILY,
          questionRefIds: "",
        }),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the new journal page, shown", () => {
  const QUESTIONS = [
    aJournalQuestion("w1", "Best moment?"),
    aJournalQuestion("w2", "Any regrets?"),
    aJournalQuestion("d1", "How was today?", RecurringTaskPeriod.DAILY),
  ];

  function show(path = PATH) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path,
      pattern: PATH,
      loaderData: {
        questions: QUESTIONS,
        orderOfQuestions: { [RecurringTaskPeriod.WEEKLY]: ["w2", "w1"] },
        includeAspectsInNote: true,
        includeGoalsInNote: false,
      },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("makes a journal of the week with its questions, in their order", async () => {
    const { user, posts } = show();

    const names = await screen.findAllByText(/^(Best moment|Any regrets)\?$/u);
    expect(names.map((name) => name.textContent)).toEqual([
      "Any regrets?",
      "Best moment?",
    ]);
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "create",
        rightNow: "2026-06-15",
        period: RecurringTaskPeriod.WEEKLY,
        questionRefIds: "w2,w1",
      });
  });

  it("leaves out a question picked off", async () => {
    const { user, posts } = show();

    await user.click(await screen.findByText("Best moment?"));
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({ questionRefIds: "w2" });
  });

  it("starts from the period and the day asked for, with its questions", async () => {
    show(`${PATH}?initialPeriod=daily&initialRightNow=2026-06-10`);

    expect(await screen.findByText("How was today?")).toBeTruthy();
    expect(screen.queryByText("Best moment?")).toBeNull();
    expect(screen.getByLabelText("The Date")).toHaveValue("2026-06-10");
  });

  it("asks the questions of the period picked", async () => {
    const { user } = show();

    await user.click(await screen.findByRole("button", { name: "Daily" }));

    expect(await screen.findByText("How was today?")).toBeTruthy();
    expect(screen.queryByText("Best moment?")).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error creating the journal! Please try again!",
  });
});
