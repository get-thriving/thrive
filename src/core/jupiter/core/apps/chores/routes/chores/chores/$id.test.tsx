import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import type { ADate } from "@jupiter/webapi-client";
import { InboxTaskStatus, WorkspaceFeature } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { renderRoute } from "#/core/testing/render";
import { itExplainsLoadErrors, recordPosts } from "#/core/testing/route-page";
import {
  expectPost,
  noTagsOrContacts,
  publishPosts,
  withSummaries,
} from "#/core/testing/route-cases";
import { aChore, aChoreTask } from "#/core/apps/chores/testing/chore";
import { chorePutBackUpdateArgs } from "#/core/apps/chores/sync-changes";
import { aLifePlan, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { anAccessStatus } from "#/core/common/sub/access/testing/access-status";
import { aNote } from "#/core/common/sub/notes/testing/note";
import { aWorkspace } from "#/core/workspaces/testing/workspace";
import {
  aMealsEntry,
  anInitiative,
} from "#/core/apps/initiatives/testing/initiative";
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
  apiClient.initiatives.initiativeMeasureFindForSubject.mockResolvedValue({
    entries: [{ initiative: { ref_id: "4" } }],
  } as never);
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
    expect(
      apiClient.initiatives.initiativeMeasureFindForSubject,
    ).toHaveBeenCalledWith({ subject: "Chore:std:1" });
    expect(data).toMatchObject({
      chore: { ref_id: "1" },
      allStacks: [{ ref_id: "s1" }],
      contacts: [],
      location: null,
      timePlanActivities: [{ ref_id: "7" }],
      initiatives: [{ initiative: { ref_id: "4" } }],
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
  it("saves one row, changing only its fields, and stays on the chore", async () => {
    apiClient.chores.choreUpdate.mockResolvedValue({
      updated_chore: { ref_id: "1" },
    } as never);

    const result = await page.action(
      actionArgs(
        PATH,
        {
          intent: "row",
          row: "dates",
          startAtDate: "2026-06-01",
          endAtDate: "",
        },
        PARAMS,
      ),
    );

    expect(apiClient.chores.choreUpdate.mock.lastCall![0]).toMatchObject({
      ref_id: "1",
      start_at_date: { should_change: true, value: "2026-06-01" },
      end_at_date: { should_change: true, value: null },
      name: { should_change: false },
      must_do: { should_change: false },
      eisen: { should_change: false },
    });
    expect(result).toEqual({
      theType: "no-error-some-data",
      data: { updated_chore: { ref_id: "1" } },
    });
  });

  it("puts the chore back as its tasks have it, and stays on it", async () => {
    const chore = aChore("1", "Sweep");
    apiClient.chores.choreLoad.mockResolvedValue({ chore } as never);
    apiClient.chores.choreUpdate.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "put-back" }, PARAMS),
    );

    expect(apiClient.chores.choreLoad).toHaveBeenCalledWith({
      ref_id: "1",
      allow_archived: false,
    });
    expect(apiClient.chores.choreUpdate).toHaveBeenCalledWith(
      chorePutBackUpdateArgs(chore),
    );
    expect(result).toMatchObject({ theType: "no-error-no-data" });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.chores.choreUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "x" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  it.each([
    ["gen", "choreRegen", null],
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
      to: null,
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

describe("the chore page's revalidation", () => {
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

  it("loads the chore again after a row its tasks copy, for the Sync section", () => {
    expect(after({ intent: "row", row: "eisen", eisen: "urgent" })).toBe(true);
  });

  it("does not after one they don't, as the row shows it", () => {
    expect(after({ intent: "row", row: "must-do", mustDo: "true" })).toBe(
      false,
    );
    expect(after({ intent: "row" })).toBe(false);
  });

  it("loads it again after anything else", () => {
    expect(after({ intent: "create-note" })).toBe(true);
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
        initiatives: [
          {
            initiative: anInitiative("1", "Year of health"),
            measure: aMealsEntry(),
          },
        ],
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

  it("says what a sync of the chore would change", async () => {
    show({
      loaded: {
        chore: {
          ...CHORE,
          name: "Sweep the porch",
          sync_pending_since: "2026-06-02T09:00:00Z",
        },
      },
    });

    expect(
      (await screen.findByText(/This chore's tasks don't have/u)).closest(
        "#chore-sync",
      ),
    ).toBeTruthy();
    expect(
      document.querySelector("[data-sync-change='Name']")!.textContent,
    ).toBe("Name: Sweep → Sweep the porch");
    expect(screen.getByRole("button", { name: "Put back" })).toHaveAttribute(
      "value",
      "put-back",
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

  it("says which initiatives it is in, and can go in another", async () => {
    show();

    const row = await screen.findByRole("link", { name: /Year of health/u });
    expect(row).toHaveAttribute("href", "/app/workspace/apps/initiatives/1");
    expect(row).toHaveTextContent("On track");
    expect(
      screen
        .getByRole("link", { name: "Add To Initiative" })
        .getAttribute("href"),
    ).toMatch("/app/workspace/apps/initiatives/add?subject=");
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find chore #1!",
    error: "There was an error loading chore #1! Please try again!",
  });
});
