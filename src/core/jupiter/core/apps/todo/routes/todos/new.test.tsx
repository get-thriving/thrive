import { screen } from "@testing-library/react";
import { Difficulty, Eisen } from "@jupiter/webapi-client";
import { describe, expect, it, vi } from "vitest";

import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import * as page from "#/core/apps/todo/routes/todos/new";
import { CREATE_AND_ANOTHER_INTENT } from "#/core/infra/create-and-another";
import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import { locationOf } from "#/core/testing/route-cases";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/todos/new";

const FORM = {
  name: "Write the report",
  eisen: Eisen.IMPORTANT,
  difficulty: Difficulty.MEDIUM,
};

describe("the new todo page", () => {
  it("loads the life plan and the due date asked for", async () => {
    apiClient.application.getSummaries.mockResolvedValue({
      root_aspect: { ref_id: "1" },
      life_plan: null,
      aspects: [],
      chapters: [],
      goals: [],
      milestones: [],
    } as never);

    expect(
      await page.loader(loaderArgs(`${PATH}?initialDueDate=week`)),
    ).toEqual(
      expect.objectContaining({
        rootAspect: { ref_id: "1" },
        timePlan: null,
        initialDueDate: "week",
      }),
    );
  });

  it("has no due date when none is asked for", async () => {
    apiClient.application.getSummaries.mockResolvedValue({} as never);

    expect(await page.loader(loaderArgs(PATH))).toMatchObject({
      initialDueDate: null,
    });
  });

  it("creates the todo and opens it", async () => {
    apiClient.todo.todoTaskCreate.mockResolvedValue({
      new_todo_task: { ref_id: "4" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "create", ...FORM }),
    );

    expect(apiClient.todo.todoTaskCreate).toHaveBeenCalledWith(
      expect.objectContaining({ name: "Write the report" }),
    );
    expect(locationOf(result)).toBe("/app/workspace/apps/todos/4");
  });

  it("comes back to a blank form to make another", async () => {
    apiClient.todo.todoTaskCreate.mockResolvedValue({
      new_todo_task: { ref_id: "4" },
    } as never);

    const result = await page.action(
      actionArgs(`${PATH}?initialDueDate=week`, {
        intent: CREATE_AND_ANOTHER_INTENT,
        ...FORM,
      }),
    );

    expect(locationOf(result)).toMatch(/^\/app\/workspace\/apps\/todos\/new/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.todo.todoTaskCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(actionArgs(PATH, { intent: "create", ...FORM })),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the new todo page, shown", () => {
  it("posts the todo to make", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: {
        lifePlan: aLifePlan(),
        allAspects: [anAspect("1", "Life", null)],
        allChapters: [],
        allGoals: [],
        allMilestones: [],
        timePlan: null,
        initialDueDate: null,
      },
      action: posts.action,
    });

    await user.type(await screen.findByLabelText("Name"), "Call the bank");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "create",
        name: "Call the bank",
      });
  });

  function showWithPosts() {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      loaderData: {
        lifePlan: aLifePlan(),
        allAspects: [anAspect("1", "Life", null)],
        allChapters: [],
        allGoals: [],
        allMilestones: [],
        timePlan: null,
        initialDueDate: null,
      },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("makes it and starts the next one on ↵, from the name, which has the focus", async () => {
    const { user, posts } = showWithPosts();

    const name = await screen.findByLabelText("Name");
    expect(name).toHaveFocus();
    await user.type(name, "Call the bank{Enter}");

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "create-and-another",
        name: "Call the bank",
        eisen: "regular",
      });
    expect(posts.all).toHaveLength(1);
  });

  it("makes it and opens it on ⌘↵", async () => {
    const { user, posts } = showWithPosts();

    await user.type(await screen.findByLabelText("Name"), "Call the bank");
    await user.keyboard("{Control>}{Enter}{/Control}");

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create", name: "Call the bank" });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error creating the todo task! Please try again!",
  });
});
