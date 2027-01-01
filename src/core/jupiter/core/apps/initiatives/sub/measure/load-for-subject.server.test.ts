import { NamedEntityTag, WorkspaceFeature } from "@jupiter/webapi-client";
import { expect, it } from "vitest";

import { loadInitiativesForSubject } from "#/core/apps/initiatives/sub/measure/load-for-subject.server";
import { apiClient } from "#/core/testing/fake-api-client";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const HABIT = { tag: NamedEntityTag.HABIT, refId: "7" } as const;

it("loads those something is in", async () => {
  apiClient.initiatives.initiativeMeasureFindForSubject.mockResolvedValue({
    entries: [{ initiative: { ref_id: "4" } }],
  } as never);

  expect(
    await loadInitiativesForSubject(apiClient as never, aWorkspace(), HABIT),
  ).toEqual([{ initiative: { ref_id: "4" } }]);
  expect(
    apiClient.initiatives.initiativeMeasureFindForSubject,
  ).toHaveBeenCalledWith({ subject: "Habit:std:7" });
});

it("has none, and asks for none, without the app for them", async () => {
  const workspace = aWorkspace([WorkspaceFeature.INITIATIVES]);

  expect(
    await loadInitiativesForSubject(apiClient as never, workspace, HABIT),
  ).toEqual([]);
  expect(
    apiClient.initiatives.initiativeMeasureFindForSubject,
  ).not.toHaveBeenCalled();
});
