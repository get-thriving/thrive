import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import {
  ARCHIVE_AND_REMOVE_INTENTS,
  expectPost,
  withSummaries,
} from "#/core/testing/route-cases";
import { aNote } from "#/core/common/sub/notes/testing/note";
import { aTag } from "#/core/common/sub/tags/testing/tag";
import { aGoal, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import {
  anInitiative,
  anInitiativeFound,
} from "#/core/apps/initiatives/testing/initiative";
import * as page from "#/core/apps/life_plan/routes/life-plan/goals/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/life-plan/goals/5";
const PATTERN = "/app/workspace/apps/life-plan/goals/:id";
const PARAMS = { id: "5" };

describe("the goal page's loader", () => {
  it("loads the goal, its note and tags", async () => {
    withSummaries([], {
      root_aspect: { ref_id: "1" },
      aspects: [{ ref_id: "1" }],
    });
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.initiatives.initiativeFind.mockResolvedValue({
      entries: [{ initiative: { ref_id: "4" } }],
    } as never);
    apiClient.lifePlan.goalLoad.mockResolvedValue({
      goal: { ref_id: "5" },
      tags: [{ ref_id: "t" }],
      note: { ref_id: "n" },
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      rootAspect: { ref_id: "1" },
      goal: { ref_id: "5" },
      tags: [{ ref_id: "t" }],
      note: { ref_id: "n" },
      initiatives: [{ initiative: { ref_id: "4" } }],
    });
    expect(apiClient.initiatives.initiativeFind).toHaveBeenCalledWith(
      expect.objectContaining({ filter_goal_ref_ids: ["5"] }),
    );
  });

  it("is not found for a goal that is not there", async () => {
    withSummaries();
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.initiatives.initiativeFind.mockResolvedValue({
      entries: [{ initiative: { ref_id: "4" } }],
    } as never);
    apiClient.lifePlan.goalLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the goal page's action", () => {
  beforeEach(() => {
    apiClient.lifePlan.goalLoad.mockResolvedValue({
      goal: { ref_id: "5", aspect_ref_id: "2", parent_goal_ref_id: "3" },
    } as never);
  });

  it.each([
    [
      { row: "name", name: "Run" },
      {
        name: { should_change: true, value: "Run" },
        aspect_ref_id: { should_change: false },
        parent_goal_ref_id: { should_change: false },
      },
    ],
    [
      { row: "placement", aspect: "4", parentGoal: "" },
      {
        name: { should_change: false },
        aspect_ref_id: { should_change: true, value: "4" },
        parent_goal_ref_id: { should_change: true, value: null },
      },
    ],
    [
      { row: "placement", aspect: "2", parentGoal: "3" },
      {
        name: { should_change: false },
        aspect_ref_id: { should_change: true, value: "2" },
        parent_goal_ref_id: { should_change: true, value: "3" },
      },
    ],
  ])("saves the row %o alone, and stays", async (row, changes) => {
    apiClient.lifePlan.goalUpdate.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "row", ...row }, PARAMS),
    );

    expect(apiClient.lifePlan.goalUpdate).toHaveBeenCalledWith({
      ref_id: "5",
      ...changes,
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.lifePlan.goalUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "x" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  it("adds a note and stays on the Goal", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "Goal:std:5", content: [] },
      to: PATH,
    });
  });

  it.each(ARCHIVE_AND_REMOVE_INTENTS)(
    "does %s and goes back to the list",
    async (intent, verb) => {
      await expectPost(page.action, {
        path: PATH,
        params: PARAMS,
        form: { intent },
        calls: `lifePlan.goal${verb}`,
        with: { ref_id: "5" },
        to: "/app/workspace/apps/life-plan/goals",
      });
    },
  );
});

describe("the goal page, shown", () => {
  const TAG = aTag("t", "Focus");

  function show(overrides: object = {}, note: unknown = null) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        rootAspect: anAspect("1", "Life", null),
        allAspects: [
          anAspect("1", "Life", null, ["2", "3"]),
          anAspect("2", "Health", "1"),
          anAspect("3", "Work", "1"),
        ],
        allGoals: [
          aGoal("g", "Run", "2"),
          aGoal("5", "Health stuff", "2", "g"),
        ],
        goal: {
          ...aGoal("5", "Health stuff", "2", "g"),
          archived: false,
          ...overrides,
        },
        tags: [TAG],
        note,
        initiatives: [anInitiativeFound(anInitiative("1", "Year of health"))],
        allTags: [TAG],
      },
      action: posts.action,
    });
    return { ...rendered, posts };
  }

  it("saves its name as a row, with no Save", async () => {
    const { user, posts } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveValue("Health stuff");
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    await user.clear(name);
    await user.type(name, "Fresh{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Fresh" });
  });

  it("holds an empty name", async () => {
    const { user, posts } = show();

    await user.clear(await screen.findByRole("textbox", { name: "Name" }));
    await user.keyboard("{Enter}");

    await expect
      .poll(() =>
        document
          .querySelector("[data-inline-row='name']")
          ?.getAttribute("data-inline-state"),
      )
      .toBe("held");
    expect(posts.all).toHaveLength(0);
  });

  it("moves it to another aspect, as its row", async () => {
    const { user, posts } = show();

    await user.click(await screen.findByRole("combobox", { name: "Aspect" }));
    await user.click(await screen.findByRole("option", { name: /Work/u }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "row",
        row: "placement",
        aspect: "3",
        parentGoal: "",
      });
  });

  it("offers a note when there is none", async () => {
    const { user, posts } = show();

    await user.click(
      await screen.findByRole("button", { name: "Create Note" }),
    );

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "create-note",
      });
  });

  it("shows the note there is", async () => {
    show({}, aNote());

    expect(await screen.findByText(/Walk at dawn/u)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Create Note" })).toBeNull();
  });

  it("does not change an archived goal", async () => {
    show({ archived: true });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  it("lists its initiatives, and can have a new one", async () => {
    show();

    expect(
      await screen.findByRole("link", { name: /Year of health/u }),
    ).toHaveAttribute("href", "/app/workspace/apps/initiatives/1");
    expect(
      screen.getByRole("link", { name: "New Initiative" }),
    ).toHaveAttribute(
      "href",
      "/app/workspace/apps/initiatives/new?aspect=2&goal=5",
    );
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find the goal!",
    error: "There was an error loading the goal! Please try again!",
  });
});
