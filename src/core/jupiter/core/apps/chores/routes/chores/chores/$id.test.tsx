import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { ADate } from "@jupiter/webapi-client";
import {
  Difficulty,
  Eisen,
  InboxTaskStatus,
  WorkspaceFeature,
} from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import {
  expectPost,
  noTagsOrContacts,
  publishPosts,
  withSummaries,
} from "#/core/testing/route-cases";
import { aChore, aChoreTask } from "#/core/apps/chores/testing/chore";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import { aNote } from "#/core/common/sub/notes/testing/note";
import { aWorkspace } from "#/core/workspaces/testing/workspace";
import * as page from "#/core/apps/chores/routes/chores/chores/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/chores/chores/1";
const PARAMS = { id: "1" };
const CHORES = "/app/workspace/apps/chores/chores";

function withChore(closed: WorkspaceFeature[], stack: unknown = null) {
  withSummaries(closed);
  noTagsOrContacts();
  apiClient.chores.choreStackFind.mockResolvedValue({
    entries: [{ chore_stack: { ref_id: "s1" } }],
  } as never);
  apiClient.chores.choreLoad.mockResolvedValue({
    chore: { ref_id: "1" },
    contacts: [],
    inbox_tasks: [],
    inbox_tasks_total_cnt: 0,
    inbox_tasks_page_size: 10,
    stack,
    time_event_blocks: [],
  } as never);
}

const FIELDS = {
  intent: "update",
  name: "Sweep the porch",
  eisen: Eisen.REGULAR,
  difficulty: Difficulty.EASY,
};

describe("the chore page's loader", () => {
  it("loads the chore, the page of its tasks and its time plan activities", async () => {
    withChore([]);
    apiClient.timePlans.timePlanActivityFindForTarget.mockResolvedValue({
      entries: [{ ref_id: "7" }],
    } as never);

    const data = await page.loader(
      loaderArgs(`${PATH}?inboxTasksRetrieveOffset=20`, PARAMS),
    );

    expect(apiClient.chores.choreLoad).toHaveBeenCalledWith(
      expect.objectContaining({ ref_id: "1", inbox_task_retrieve_offset: 20 }),
    );
    expect(
      apiClient.timePlans.timePlanActivityFindForTarget,
    ).toHaveBeenCalledWith(expect.objectContaining({ target: "Chore:std:1" }));
    expect(data).toMatchObject({
      chore: { ref_id: "1" },
      allStacks: [{ ref_id: "s1" }],
      contacts: [],
      location: null,
      timePlanActivities: [{ ref_id: "7" }],
    });
  });

  it("offers the chore's own stack, archived as it may be", async () => {
    withChore([WorkspaceFeature.TIME_PLANS], { ref_id: "s2", archived: true });

    const data = await page.loader(loaderArgs(PATH, PARAMS));

    expect(data?.allStacks).toEqual([
      { ref_id: "s1" },
      { ref_id: "s2", archived: true },
    ]);
    expect(data?.timePlanActivities).toBeUndefined();
  });

  it("does not offer the stack twice", async () => {
    withChore([WorkspaceFeature.TIME_PLANS], { ref_id: "s1" });

    expect((await page.loader(loaderArgs(PATH, PARAMS)))?.allStacks).toEqual([
      { ref_id: "s1" },
    ]);
  });
});

describe("the chore page's action", () => {
  it("saves the chore, the blanks left unset", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { ...FIELDS, actionableFromDay: "", dueAtDay: "3", stack: "" },
      calls: "chores.choreUpdate",
      with: expect.objectContaining({
        ref_id: "1",
        name: { should_change: true, value: "Sweep the porch" },
        aspect_ref_id: { should_change: false },
        stack_ref_id: { should_change: true, value: null },
        actionable_from_day: { should_change: true, value: undefined },
        due_at_day: { should_change: true, value: 3 },
        must_do: { should_change: true, value: false },
        skip_rule: { should_change: true, value: undefined },
        start_at_date: { should_change: true, value: undefined },
      }),
      to: CHORES,
    });
  });

  it("files the chore under its aspect and stack, with its dates", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: {
        ...FIELDS,
        aspect: "2",
        goal: "10",
        stack: "s1",
        skipRule: "even",
        startAtDate: "2026-06-01",
        endAtDate: "2026-12-31",
        suspended: "on",
      },
      calls: "chores.choreUpdate",
      with: expect.objectContaining({
        aspect_ref_id: { should_change: true, value: "2" },
        chapter_ref_id: { should_change: true, value: undefined },
        goal_ref_id: { should_change: true, value: "10" },
        stack_ref_id: { should_change: true, value: "s1" },
        skip_rule: { should_change: true, value: "even" },
        start_at_date: { should_change: true, value: "2026-06-01" },
        end_at_date: { should_change: true, value: "2026-12-31" },
        suspended: { should_change: true, value: true },
      }),
      to: CHORES,
    });
  });

  it.each([
    ["gen", "choreRegen", PATH],
    ["archive", "choreArchive", CHORES],
    ["remove", "choreRemove", CHORES],
  ])("does %s", async (intent, method, to) => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `chores.${method}`,
      with: { ref_id: "1" },
      to,
    });
  });

  it("adds a note", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "Chore:std:1", content: [] },
      to: PATH,
    });
  });

  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(page.action, post);
  });
});

describe("the chore page, shown", () => {
  const PATTERN = "/app/workspace/apps/chores/chores/:id";
  const CHORE = aChore("1", "Sweep");

  function show(
    options: { loaded?: object; without?: WorkspaceFeature[] } = {},
  ) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        chore: CHORE,
        tags: [],
        note: null,
        aspect: anAspect("1", "Life", null),
        chapter: null,
        goal: null,
        inboxTasks: [aChoreTask("7", { due_date: "2026-06-15" as ADate })],
        inboxTasksTotalCnt: 1,
        inboxTasksPageSize: 10,
        lifePlan: aLifePlan(),
        allAspects: [anAspect("1", "Life", null)],
        allChapters: [],
        allGoals: [],
        allMilestones: [],
        allTags: [],
        contacts: [],
        location: null,
        allContacts: [],
        allStacks: [],
        timeEventBlocks: [],
        publishEntity: null,
        owner: { ref_id: "1", name: "Ada" },
        accessStatus: anAccessStatus("Chore:std:1"),
        timePlanActivities: [],
        ...options.loaded,
      },
      action: posts.action,
      topLevelInfo:
        options.without === undefined
          ? {}
          : { workspace: aWorkspace(options.without) },
      routes: [
        {
          path: "/app/workspace/core/inbox-tasks/update-status-and-eisen",
          action: posts.action,
        },
      ],
    });
    return { ...rendered, posts };
  }

  it("shows the chore, its time plans and its tasks", async () => {
    show();

    expect(await screen.findByDisplayValue("Sweep")).toBeTruthy();
    expect(screen.getByText("Task 7")).toBeTruthy();
    expect(
      screen
        .getAllByRole("link", { name: "Add" })
        .map((link) => link.getAttribute("href")),
    ).toContain(
      "/app/workspace/apps/time-plans/add-chore-to-plans?choreRefId=1",
    );
  });

  it.each([
    ["Mark done", InboxTaskStatus.DONE],
    ["Mark not done", InboxTaskStatus.NOT_DONE],
  ])("can %s a task", async (button, status) => {
    const { user, posts } = show();

    await user.click(await screen.findByRole("button", { name: button }));

    await expect.poll(() => posts.last()).toEqual({ id: "7", status });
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
  });

  it("changes nothing of an archived chore", async () => {
    show({ loaded: { chore: { ...CHORE, archived: true } } });

    await screen.findByText("Task 7");
    expect(screen.queryByRole("button", { name: "Mark done" })).toBeNull();
  });

  it("leaves out the time events and the time plans when they are off", async () => {
    show({ without: [WorkspaceFeature.SCHEDULE, WorkspaceFeature.TIME_PLANS] });

    await screen.findByText("Task 7");
    expect(screen.queryByRole("link", { name: "Add" })).toBeNull();
    expect(screen.queryByText("Time Events")).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find chore #1!",
    error: "There was an error loading chore #1! Please try again!",
  });
});
