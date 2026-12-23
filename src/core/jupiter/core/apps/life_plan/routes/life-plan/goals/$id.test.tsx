// @vitest-environment node
import { beforeEach, describe, expect, it, vi } from "vitest";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import {
  ARCHIVE_AND_REMOVE_INTENTS,
  expectPost,
  withSummaries,
} from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/life_plan/routes/life-plan/goals/$id";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/life-plan/goals/5";
const PARAMS = { id: "5" };

describe("the goal page's loader", () => {
  it("loads the goal, its note and tags", async () => {
    withSummaries([], {
      root_aspect: { ref_id: "1" },
      aspects: [{ ref_id: "1" }],
    });
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.lifePlan.goalLoad.mockResolvedValue({
      goal: { ref_id: "5" },
      tags: [{ ref_id: "t" }],
      note: { ref_id: "n" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      rootAspect: { ref_id: "1" },
      goal: { ref_id: "5" },
      tags: [{ ref_id: "t" }],
      note: { ref_id: "n" },
    });
  });

  it("is not found for a goal that is not there", async () => {
    withSummaries();
    apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
    apiClient.lifePlan.goalLoad.mockRejectedValue(makeApiError(404));

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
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

  it("moves the goal to another aspect and makes it a top goal", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Run", aspect: "4" },
      calls: "lifePlan.goalUpdate",
      with: {
        ref_id: "5",
        name: { should_change: true, value: "Run" },
        aspect_ref_id: { should_change: true, value: "4" },
        parent_goal_ref_id: { should_change: true, value: null },
      },
      to: PATH,
    });
  });

  it("changes neither when they are the same", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Run", aspect: "2", parent_goal: "3" },
      calls: "lifePlan.goalUpdate",
      with: expect.objectContaining({
        aspect_ref_id: { should_change: false, value: "2" },
        parent_goal_ref_id: { should_change: false, value: "3" },
      }),
      to: PATH,
    });
  });
  it("adds a note and stays on the Goal", async () => {
    await expectPost(action, {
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
      await expectPost(action, {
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
