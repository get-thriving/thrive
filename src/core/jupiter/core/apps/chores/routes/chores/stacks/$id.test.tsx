// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { WorkspaceFeature } from "@jupiter/webapi-client";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import {
  expectPost,
  noTagsOrContacts,
  publishPosts,
  withSummaries,
} from "#/core/testing/route-cases";
import { action, loader } from "#/core/apps/chores/routes/chores/stacks/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/chores/stacks/s1";
const PARAMS = { id: "s1" };
const STACKS = "/app/workspace/apps/chores/stacks";

function withStack(closed: WorkspaceFeature[]) {
  withSummaries(closed);
  noTagsOrContacts();
  apiClient.chores.choreFind.mockResolvedValue({
    entries: [{ chore: { ref_id: "1" } }],
  } as never);
  apiClient.chores.choreStackLoad.mockResolvedValue({
    chore_stack: { ref_id: "s1" },
    chores: [{ ref_id: "1" }],
    tags: [],
  } as never);
}

describe("the chore stack page", () => {
  it("loads the stack, its chores and its time plan activities", async () => {
    withStack([]);
    apiClient.timePlans.timePlanActivityFindForTarget.mockResolvedValue({
      entries: [{ ref_id: "7" }],
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      choreStack: { ref_id: "s1" },
      chores: [{ ref_id: "1" }],
      allChores: [{ ref_id: "1" }],
      timePlanActivities: [{ ref_id: "7" }],
      contacts: [],
      publishEntity: null,
    });
    expect(
      apiClient.timePlans.timePlanActivityFindForTarget,
    ).toHaveBeenCalledWith(
      expect.objectContaining({ target: "ChoreStack:std:s1" }),
    );
  });

  it("asks for no time plans when the workspace has none", async () => {
    withStack([WorkspaceFeature.TIME_PLANS]);

    expect((await loader(loaderArgs(PATH, PARAMS)))?.timePlanActivities).toBe(
      undefined,
    );
  });

  it("is not found for a stack that is not there", async () => {
    withStack([WorkspaceFeature.TIME_PLANS]);
    apiClient.chores.choreStackLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("saves the stack and its chores", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Saturday", choreRefIds: "2,1" },
      calls: "chores.choreStackUpdate",
      with: {
        ref_id: "s1",
        name: { should_change: true, value: "Saturday" },
        chore_ref_ids: { should_change: true, value: ["2", "1"] },
        aspect_ref_id: { should_change: false },
        chapter_ref_id: { should_change: false },
        goal_ref_id: { should_change: false },
      },
      to: STACKS,
    });
  });

  it("files the stack under an aspect", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Saturday", aspect: "2", goal: "" },
      calls: "chores.choreStackUpdate",
      with: expect.objectContaining({
        chore_ref_ids: { should_change: true, value: [] },
        aspect_ref_id: { should_change: true, value: "2" },
        goal_ref_id: { should_change: true, value: undefined },
      }),
      to: STACKS,
    });
  });

  it("adds a note", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: "ChoreStack:std:s1", content: [] },
      to: PATH,
    });
  });

  it.each([
    ["archive", "choreStackArchive"],
    ["remove", "choreStackRemove"],
  ])("does %s", async (intent, method) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `chores.${method}`,
      with: { ref_id: "s1" },
      to: STACKS,
    });
  });

  it.each(publishPosts(PATH, PARAMS))("does %s", async (_, post) => {
    await expectPost(action, post);
  });
});
