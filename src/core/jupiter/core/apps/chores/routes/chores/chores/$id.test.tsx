// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { WorkspaceFeature, Difficulty, Eisen } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import {
  expectPost,
  noTagsOrContacts,
  publishPosts,
  withSummaries,
} from "#/core/testing/route-cases";
import { action, loader } from "#/core/apps/chores/routes/chores/chores/$id";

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

    const data = await loader(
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

    const data = await loader(loaderArgs(PATH, PARAMS));

    expect(data?.allStacks).toEqual([
      { ref_id: "s1" },
      { ref_id: "s2", archived: true },
    ]);
    expect(data?.timePlanActivities).toBeUndefined();
  });

  it("does not offer the stack twice", async () => {
    withChore([WorkspaceFeature.TIME_PLANS], { ref_id: "s1" });

    expect((await loader(loaderArgs(PATH, PARAMS)))?.allStacks).toEqual([
      { ref_id: "s1" },
    ]);
  });
});

describe("the chore page's action", () => {
  it("saves the chore, the blanks left unset", async () => {
    await expectPost(action, {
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
    await expectPost(action, {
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
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `chores.${method}`,
      with: { ref_id: "1" },
      to,
    });
  });

  it("adds a note", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "Chore:std:1", content: [] },
      to: PATH,
    });
  });

  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(action, post);
  });
});
