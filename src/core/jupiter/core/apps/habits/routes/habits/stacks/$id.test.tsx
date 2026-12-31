import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { WorkspaceFeature } from "@jupiter/webapi-client";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import {
  expectPost,
  noTagsOrContacts,
  publishPosts,
  withSummaries,
} from "#/core/testing/route-cases";
import { aHabit, aHabitStack } from "#/core/apps/habits/testing/habit";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import { aNote } from "#/core/common/sub/notes/testing/note";
import { aWorkspace } from "#/core/workspaces/testing/workspace";
import * as page from "#/core/apps/habits/routes/habits/stacks/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/habits/stacks/s1";
const PARAMS = { id: "s1" };
const STACKS = "/app/workspace/apps/habits/stacks";

function withStack(closed: WorkspaceFeature[]) {
  withSummaries(closed);
  noTagsOrContacts();
  apiClient.habits.habitFind.mockResolvedValue({
    entries: [{ habit: { ref_id: "1" } }],
  } as never);
  apiClient.habits.habitStackLoad.mockResolvedValue({
    habit_stack: { ref_id: "s1" },
    habits: [{ ref_id: "1" }],
    contacts: [],
    tags: [],
  } as never);
}

describe("the habit stack page", () => {
  it("loads the stack, its habits and its time plan activities", async () => {
    withStack([]);
    apiClient.timePlans.timePlanActivityFindForTarget.mockResolvedValue({
      entries: [{ ref_id: "7" }],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      habitStack: { ref_id: "s1" },
      habits: [{ ref_id: "1" }],
      allHabits: [{ ref_id: "1" }],
      timePlanActivities: [{ ref_id: "7" }],
      contacts: [],
      publishEntity: null,
    });
    expect(
      apiClient.timePlans.timePlanActivityFindForTarget,
    ).toHaveBeenCalledWith(
      expect.objectContaining({ target: "HabitStack:std:s1" }),
    );
  });

  it("asks for no time plans when the workspace has none", async () => {
    withStack([WorkspaceFeature.TIME_PLANS]);

    expect(
      (await page.loader(loaderArgs(PATH, PARAMS)))?.timePlanActivities,
    ).toBe(undefined);
  });

  it("is not found for a stack that is not there", async () => {
    withStack([WorkspaceFeature.TIME_PLANS]);
    apiClient.habits.habitStackLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("saves one row, changing only its fields, and stays on the stack", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "row", row: "members", members: "2, 1" },
      calls: "habits.habitStackUpdate",
      with: {
        ref_id: "s1",
        name: { should_change: false },
        habit_ref_ids: { should_change: true, value: ["2", "1"] },
        aspect_ref_id: { should_change: false },
        chapter_ref_id: { should_change: false },
        goal_ref_id: { should_change: false },
      },
      to: null,
    });
  });

  it("files the stack under an aspect, its chapter and goal with it", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "row", row: "life-plan", aspect: "2", goal: "" },
      calls: "habits.habitStackUpdate",
      with: expect.objectContaining({
        name: { should_change: false },
        aspect_ref_id: { should_change: true, value: "2" },
        chapter_ref_id: { should_change: true, value: null },
        goal_ref_id: { should_change: true, value: null },
      }),
      to: null,
    });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.habits.habitStackUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "x" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  it("adds a note", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "HabitStack:std:s1", content: [] },
      to: null,
    });
  });

  it.each([
    ["archive", "habitStackArchive"],
    ["remove", "habitStackRemove"],
  ])("does %s", async (intent, method) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `habits.${method}`,
      with: { ref_id: "s1" },
      to: STACKS,
    });
  });

  it.each(publishPosts(PATH, PARAMS, null))(
    "does %s and stays where it is",
    async (_, post) => {
      expect(await expectPost(page.action, post)).toEqual({
        theType: "no-error-no-data",
      });
    },
  );
});

describe("the habit stack page's revalidation", () => {
  const after = (form: Record<string, string>) => {
    const formData = new FormData();
    for (const [key, value] of Object.entries(form)) {
      formData.set(key, value);
    }
    const url = new URL(PATH, "http://localhost");
    return page.shouldRevalidate!({
      currentUrl: url,
      nextUrl: url,
      currentParams: {},
      nextParams: {},
      formMethod: "POST",
      formAction: PATH,
      formData,
      defaultShouldRevalidate: true,
    } as never);
  };

  it("loads the stack again after its habits change, as the page lists them", () => {
    expect(after({ intent: "row", row: "members", members: "1" })).toBe(true);
  });

  it("does not after another row, as the row shows it", () => {
    expect(after({ intent: "row", row: "name", name: "x" })).toBe(false);
  });

  it("loads it again after anything else", () => {
    expect(after({ intent: "create-note" })).toBe(true);
  });
});

describe("the habit stack page, shown", () => {
  const PATTERN = "/app/workspace/apps/habits/stacks/:id";
  const STACK = aHabitStack("s1", "Morning");

  function show(
    options: { loaded?: object; without?: WorkspaceFeature[] } = {},
  ) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        habitStack: STACK,
        habits: [aHabit("2", "Stretch"), aHabit("1", "Floss")],
        tags: [],
        note: null,
        aspect: anAspect("1", "Life", null),
        chapter: null,
        goal: null,
        lifePlan: aLifePlan(),
        allAspects: [anAspect("1", "Life", null)],
        allChapters: [],
        allGoals: [],
        allMilestones: [],
        allTags: [],
        contacts: [],
        location: null,
        allContacts: [],
        allHabits: [aHabit("1", "Floss"), aHabit("2", "Stretch")],
        timePlanActivities: [],
        publishEntity: null,
        owner: { ref_id: "1", name: "Ada" },
        accessStatus: anAccessStatus("HabitStack:std:s1"),
        ...options.loaded,
      },
      action: posts.action,
      topLevelInfo:
        options.without === undefined
          ? {}
          : { workspace: aWorkspace(options.without) },
    });
    return { ...rendered, posts };
  }

  it("shows the stack's habits, in order, and its time plans", async () => {
    show();

    const links = await screen.findAllByRole("link", {
      name: /Floss|Stretch/u,
    });
    expect(links.map((link) => link.getAttribute("href"))).toEqual(
      expect.arrayContaining([
        "/app/workspace/apps/habits/habits/1",
        "/app/workspace/apps/habits/habits/2",
      ]),
    );
    expect(
      screen
        .getAllByRole("link", { name: "Add" })
        .map((link) => link.getAttribute("href")),
    ).toContain(
      "/app/workspace/apps/time-plans/add-habit-stack-to-plans?habitStackRefId=s1",
    );
  });

  it("offers a note when there is none", async () => {
    const { user, posts } = show();

    await user.click(
      await screen.findByRole("button", { name: "Create Note" }),
    );

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create-note" });
  });

  it("shows the note there is", async () => {
    show({ loaded: { note: aNote() } });

    expect(await screen.findByText(/Walk at dawn/u)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Create Note" })).toBeNull();
  });

  it("leaves out the time events and the time plans when they are off", async () => {
    show({ without: [WorkspaceFeature.SCHEDULE, WorkspaceFeature.TIME_PLANS] });

    await screen.findAllByRole("link", { name: /Floss/u });
    expect(screen.queryByRole("link", { name: "Add" })).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find habit stack with ID s1!",
    error:
      "There was an error loading habit stack with ID s1! Please try again!",
  });
});
