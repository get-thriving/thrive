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

  it("saves the name row alone, and stays", async () => {
    apiClient.workspaces.workspaceUpdate.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "row", row: "name", name: "Home" }),
    );

    expect(apiClient.workspaces.workspaceUpdate).toHaveBeenCalledWith({
      name: { should_change: true, value: "Home" },
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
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

  it("says what the WebAPI refused about a row", async () => {
    apiClient.workspaces.workspaceUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "x" }),
      ),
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

  it("saves the name as a row, with no Save", async () => {
    const { posts, user } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveValue("Home");
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    await user.clear(name);
    await user.type(name, "Work{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Work" });
  });

  it("posts no empty name", async () => {
    const { posts, user } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "{Enter}");

    expect(await screen.findByText(/A workspace needs a name/u)).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });

  it("turns apps on and off", async () => {
    const { posts, user } = show();

    const chores = await screen.findByRole("checkbox", { name: "Chores" });
    const calendar = screen.getByRole("checkbox", { name: "Calendar" });
    expect(chores).not.toBeChecked();
    expect(calendar).toBeChecked();
    await user.click(chores);
    await user.click(calendar);
    await user.click(screen.getByRole("button", { name: "Change Apps" }));

    await expect
      .poll(() => posts.last()?.featureFlags)
      .toContain(WorkspaceFeature.CHORES);
    expect(posts.last()?.featureFlags).not.toContain(WorkspaceFeature.SCHEDULE);
    expect(posts.last()?.intent).toBe("change-feature-flags");
  });

  it("links to what each app does", async () => {
    show();

    expect(
      await screen.findByRole("link", { name: "what each app does" }),
    ).toHaveAttribute("href", "https://docs.example/concepts/apps");
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error updating the workspace! Please try again!",
  });
});
