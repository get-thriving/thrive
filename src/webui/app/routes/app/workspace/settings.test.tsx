// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";
import { WorkspaceFeature } from "@jupiter/webapi-client";

import { action, loader } from "~/routes/app/workspace/settings";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/settings";

describe("the workspace settings", () => {
  it("loads the workspace", async () => {
    apiClient.workspaces.workspaceLoad.mockResolvedValue({
      workspace: { ref_id: "w" },
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({
      workspace: { ref_id: "w" },
    });
  });

  it("renames the workspace and reloads the app", async () => {
    await expectPost(action, {
      path: PATH,
      form: { intent: "update", name: "Home" },
      calls: "workspaces.workspaceUpdate",
      with: { name: { should_change: true, value: "Home" } },
      to: PATH,
    });
  });

  it.each([
    [[WorkspaceFeature.CHORES, WorkspaceFeature.HABITS]],
    [[WorkspaceFeature.TODO_TASK]],
    [[]],
  ])("turns on the features %j", async (flags) => {
    await expectPost(action, {
      path: PATH,
      form: { intent: "change-feature-flags", featureFlags: flags },
      calls: "workspaces.workspaceChangeFeatureFlags",
      with: { feature_flags: flags },
      to: PATH,
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.workspaces.workspaceUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await action(actionArgs(PATH, { intent: "update", name: "x" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
