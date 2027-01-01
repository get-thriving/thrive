import { WorkspaceFeature } from "@jupiter/webapi-client";
import { expect, it } from "vitest";

import { loadInitiativesForLifePlan } from "#/core/apps/initiatives/load-for-life-plan.server";
import { apiClient } from "#/core/testing/fake-api-client";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

it("loads those of a part of the life plan, and how they are going", async () => {
  apiClient.initiatives.initiativeFind.mockResolvedValue({
    entries: [{ initiative: { ref_id: "4" } }],
  } as never);

  expect(
    await loadInitiativesForLifePlan(apiClient as never, aWorkspace(), {
      filter_goal_ref_ids: ["7"],
    }),
  ).toEqual([{ initiative: { ref_id: "4" } }]);
  expect(apiClient.initiatives.initiativeFind).toHaveBeenCalledWith({
    allow_archived: false,
    include_measures: true,
    include_tags: false,
    include_life_plan: false,
    include_notes: false,
    filter_goal_ref_ids: ["7"],
  });
});

it("has none, and asks for none, without the app for them", async () => {
  const workspace = aWorkspace([WorkspaceFeature.INITIATIVES]);

  expect(
    await loadInitiativesForLifePlan(apiClient as never, workspace),
  ).toEqual([]);
  expect(apiClient.initiatives.initiativeFind).not.toHaveBeenCalled();
});
