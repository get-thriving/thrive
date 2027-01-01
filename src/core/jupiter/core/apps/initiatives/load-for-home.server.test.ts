import type { EntityId } from "@jupiter/webapi-client";
import { InitiativeStatus, WorkspaceFeature } from "@jupiter/webapi-client";
import { expect, it } from "vitest";

import { loadInitiativesForHome } from "#/core/apps/initiatives/load-for-home.server";
import { apiClient } from "#/core/testing/fake-api-client";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const CHOSEN = ["4", "5"] as EntityId[];
const WITH_MEASURES = {
  allow_archived: false,
  include_measures: true,
  include_tags: false,
  include_life_plan: false,
  include_notes: false,
};

it("finds those in progress and the chosen ones", async () => {
  apiClient.initiatives.initiativeFind.mockImplementation((async (args: {
    filter_ref_ids?: string[];
  }) => ({
    entries: [{ initiative: { ref_id: args.filter_ref_ids ? "4" : "1" } }],
  })) as never);

  expect(
    await loadInitiativesForHome(apiClient as never, aWorkspace(), {
      inProgress: true,
      chosenRefIds: CHOSEN,
    }),
  ).toEqual({
    inProgress: [{ initiative: { ref_id: "1" } }],
    chosen: [{ initiative: { ref_id: "4" } }],
  });
  expect(apiClient.initiatives.initiativeFind).toHaveBeenCalledWith({
    ...WITH_MEASURES,
    filter_statuses: [InitiativeStatus.IN_PROGRESS],
  });
  expect(apiClient.initiatives.initiativeFind).toHaveBeenCalledWith({
    ...WITH_MEASURES,
    filter_ref_ids: CHOSEN,
  });
});

it.each([
  ["when no widget needs any", aWorkspace(), false, []],
  [
    "without the app for them",
    aWorkspace([WorkspaceFeature.INITIATIVES]),
    true,
    CHOSEN,
  ],
])("asks for none %s", async (_, workspace, inProgress, chosenRefIds) => {
  expect(
    await loadInitiativesForHome(apiClient as never, workspace, {
      inProgress,
      chosenRefIds,
    }),
  ).toEqual({ inProgress: [], chosen: [] });
  expect(apiClient.initiatives.initiativeFind).not.toHaveBeenCalled();
});
