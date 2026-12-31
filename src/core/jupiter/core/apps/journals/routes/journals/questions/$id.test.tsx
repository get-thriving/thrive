import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { expectPost } from "#/core/testing/route-cases";
import { aJournalQuestion } from "#/core/apps/journals/testing/journal";
import * as page from "#/core/apps/journals/routes/journals/questions/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/journals/questions/q1";
const PARAMS = { id: "q1" };

describe("the journal question page", () => {
  it("loads the question", async () => {
    apiClient.journals.journalQuestionLoad.mockResolvedValue({
      journal_question: { ref_id: "q1" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      journalQuestion: { ref_id: "q1" },
    });
  });

  it("is not found for a question that is not there", async () => {
    apiClient.journals.journalQuestionLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("saves the name row alone, and stays", async () => {
    apiClient.journals.journalQuestionUpdate.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(
        PATH,
        { intent: "row", row: "name", name: "What went badly?" },
        PARAMS,
      ),
    );

    expect(apiClient.journals.journalQuestionUpdate).toHaveBeenCalledWith({
      ref_id: "q1",
      name: { should_change: true, value: "What went badly?" },
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });
  it("says what the WebAPI refused about a row", async () => {
    apiClient.journals.journalQuestionUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Name is too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "x" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  it.each([
    [
      "archive",
      "journalQuestionArchive",
      "/app/workspace/apps/journals/questions",
    ],
    [
      "remove",
      "journalQuestionRemove",
      "/app/workspace/apps/journals/questions",
    ],
  ])("does %s", async (intent, method, to) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `journals.${method}`,
      with: { ref_id: "q1" },
      to,
    });
  });
});

describe("the journal question page, shown", () => {
  const PATTERN = "/app/workspace/apps/journals/questions/:id";

  function show(archived = false) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        journalQuestion: {
          ...aJournalQuestion("q1", "Best moment?"),
          archived,
        },
      },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("saves the name as a row, with no Save", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(screen.queryByRole("button", { name: "Update" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    await user.clear(name);
    await user.type(name, "Best hour?{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Best hour?" });
  });

  it("posts no empty name", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "{Enter}");

    expect(await screen.findByText(/A question needs a name/u)).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });

  it("changes nothing of an archived question", async () => {
    show(true);

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find journal question #q1!",
    error: "There was an error loading journal question #q1! Please try again!",
  });
});
