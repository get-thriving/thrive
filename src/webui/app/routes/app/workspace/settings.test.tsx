import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { expectPost } from "@jupiter/core/testing/route-cases";
import { WorkspaceFeature, FeatureControl } from "@jupiter/webapi-client";
import { aWorkspace } from "@jupiter/core/workspaces/testing/workspace";

import * as page from "~/routes/app/workspace/settings";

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

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      workspace: { ref_id: "w" },
    });
  });

  it("renames the workspace and reloads the app", async () => {
    await expectPost(page.action, {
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
    await expectPost(page.action, {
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
      await page.action(actionArgs(PATH, { intent: "update", name: "x" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the workspace settings, shown", () => {
  function show() {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      loaderData: {
        workspace: aWorkspace([WorkspaceFeature.CHORES], {
          name: "Home" as never,
        }),
      },
      action: posts.action,
      topLevelInfo: {
        workspaceFeatureFlagControls: {
          controls: Object.fromEntries(
            Object.values(WorkspaceFeature).map((f) => [
              f,
              FeatureControl.USER,
            ]),
          ) as never,
        },
      },
    });
    return { posts, ...rendered };
  }

  it("renames the workspace", async () => {
    const { posts, user } = show();

    const name = await screen.findByLabelText("Name");
    expect(name).toHaveValue("Home");
    await user.clear(name);
    await user.type(name, "Work");
    await user.click(screen.getByRole("button", { name: "Save" }));

    await expect
      .poll(() => posts.last())
      .toEqual({
        intent: "update",
        name: "Work",
      });
  });

  it("turns a feature on", async () => {
    const { posts, user } = show();

    await user.click(await screen.findByRole("switch", { name: /^Chores/u }));
    await user.click(
      screen.getByRole("button", { name: "Change Feature Flags" }),
    );

    await expect
      .poll(() => posts.last()?.featureFlags)
      .toContain(WorkspaceFeature.CHORES);
    expect(posts.last()?.intent).toBe("change-feature-flags");
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error updating the workspace! Please try again!",
  });
});
