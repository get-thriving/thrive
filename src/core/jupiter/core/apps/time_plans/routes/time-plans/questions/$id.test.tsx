import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import * as page from "#/core/apps/time_plans/routes/time-plans/questions/$id";
import { renderRoute } from "#/core/testing/render";
import { recordPosts } from "#/core/testing/route-page";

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

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      timePlanQuestion: { ref_id: "q" },
    });
  });

  it("is not found for a question that is not there", async () => {
    apiClient.timePlans.timePlanQuestionLoad.mockRejectedValue(
      makeApiError(404),
    );

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("saves the name row alone, and stays", async () => {
    apiClient.timePlans.timePlanQuestionUpdate.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(
        PATH,
        { intent: "row", row: "name", name: "What went badly?" },
        PARAMS,
      ),
    );

    expect(apiClient.timePlans.timePlanQuestionUpdate).toHaveBeenCalledWith({
      ref_id: "q",
      name: { should_change: true, value: "What went badly?" },
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.timePlans.timePlanQuestionUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Name is too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "x" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  it("archives the question and goes back to the list", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "archive" },
      calls: "timePlans.timePlanQuestionArchive",
      with: { ref_id: "q" },
      to: "/app/workspace/apps/time-plans/questions",
    });
  });

  it("removes the question and goes back to the list", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "remove" },
      calls: "timePlans.timePlanQuestionRemove",
      with: { ref_id: "q" },
      to: "/app/workspace/apps/time-plans/questions",
    });
  });
});

const QUESTION = {
  ref_id: "q",
  version: 1,
  archived: false,
  created_time: "2026-06-01T09:00:00Z",
  last_modified_time: "2026-06-01T09:00:00Z",
  name: "What went well?",
  time_plan_domain_ref_id: "1",
  period: "weekly",
};

function show(question: object = {}) {
  const posts = recordPosts();
  const rendered = renderRoute(page, {
    path: PATH,
    pattern: "/app/workspace/apps/time-plans/questions/:id",
    loaderData: { timePlanQuestion: { ...QUESTION, ...question } },
    action: posts.action,
  });
  return { ...rendered, posts };
}

describe("the page", () => {
  it("saves the name as a row", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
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

  it("shows the question, to rename it", async () => {
    show();

    expect(await screen.findByRole("textbox", { name: "Name" })).toHaveValue(
      "What went well?",
    );
    expect(screen.getByText("Weekly")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Update" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    expect(screen.getByRole("link", { name: "Close" })).toHaveAttribute(
      "href",
      "/app/workspace/apps/time-plans/questions",
    );
  });

  it("says so when the question is not there", async () => {
    renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/apps/time-plans/questions/:id",
      loader: () => {
        throw new Response("", { status: 404 });
      },
    });

    expect(
      await screen.findByText("Could not find time plan question #q!"),
    ).toBeTruthy();
  });

  it("says so when the question fails to load", async () => {
    renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/apps/time-plans/questions/:id",
      loader: () => {
        throw new Response("", { status: 500 });
      },
    });

    expect(
      await screen.findByText(
        "There was an error loading time plan question #q! Please try again!",
      ),
    ).toBeTruthy();
  });
});
