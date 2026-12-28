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
import { expectPost, locationOf } from "@jupiter/core/testing/route-cases";
import { WorkspaceFeature, FeatureControl } from "@jupiter/webapi-client";
import { saveRecoveryToken } from "@jupiter/core/auth/recovery-token.server";

import * as page from "~/routes/app/lifecycle/init/create-workspace";

// Under the DOM the tests run in, a response hides its Set-Cookie, so the
// cookie is checked where it is made.
vi.mock("@jupiter/core/auth/recovery-token.server", async (importOriginal) => {
  const actual =
    await importOriginal<
      typeof import("@jupiter/core/auth/recovery-token.server")
    >();
  return { ...actual, saveRecoveryToken: vi.fn(actual.saveRecoveryToken) };
});
vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);
vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: {
    sessionCookieSecure: true,
    sessionCookieSecret: "test-secret",
  },
}));

const PATH = "/app/lifecycle/init/create-workspace";
const FORM = {
  userTimezone: "Europe/Bucharest",
  userBirthday: "15 Jun",
  userBirthYear: "1990",
  workspaceName: "Home",
  workspaceRootAspectName: "Life",
  workspaceFirstScheduleStreamName: "Main",
  workspaceFeatureFlags: [WorkspaceFeature.CHORES, WorkspaceFeature.HABITS],
};

function topLevel(info: Record<string, unknown>) {
  apiClient.application.loadTopLevelInfo.mockResolvedValue({
    hosting: "local",
    needs_first_user: false,
    ...info,
  } as never);
}

describe("the page that makes the first workspace", () => {
  it("offers the names and the features to start with", async () => {
    topLevel({
      user: { ref_id: "ada", verified: true },
      workspace: null,
      default_workspace_name: "Work",
      default_root_aspect_name: "Life",
      default_first_schedule_stream_name: "Main",
      workspace_feature_flag_controls: { controls: {} },
      default_workspace_feature_flags: { chores: true },
    });

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      defaultWorkspaceName: "Work",
      defaultRootAspectName: "Life",
      defaultFirstScheduleStreamName: "Main",
      workspaceFeatureFlagControls: { controls: {} },
      defaultWorkspaceFeatureFlags: { chores: true },
    });
  });

  it.each([
    ["one not signed in", { user: null }, /^\/app\/lifecycle\/init\//u],
    [
      "one not verified",
      { user: { verified: false } },
      /email-verification\/verify$/u,
    ],
    [
      "one with a workspace",
      { user: { verified: true }, workspace: { ref_id: "w" } },
      /^\/app\/workspace$/u,
    ],
  ])("sends %s elsewhere", async (_, info, to) => {
    topLevel(info);

    expect(locationOf(await page.loader(loaderArgs(PATH)))).toMatch(to);
  });

  it("makes the workspace and shows the recovery token, out of the address", async () => {
    const result = (await expectPost(page.action, {
      path: PATH,
      form: FORM,
      calls: "application.initCreateWorkspace",
      with: {
        timezone: "Europe/Bucharest",
        birthday: "15 Jun",
        birth_year: 1990,
        name: "Home",
        root_aspect_name: "Life",
        first_schedule_stream_name: "Main",
        feature_flags: [WorkspaceFeature.CHORES, WorkspaceFeature.HABITS],
      },
      returns: { recovery_token: "rt-secret" },
      to: "/app/lifecycle/util/local/show-recovery-token",
    })) as Response;

    expect(result.headers.get("Location")).not.toContain("rt-secret");
    // The cookie goes only to the page itself, not to the data of it that a move
    // inside the app asks for.
    expect(result.headers.get("X-Remix-Reload-Document")).toBe("true");
    expect(saveRecoveryToken).toHaveBeenCalledWith("rt-secret", true);
  });

  it.each([[[WorkspaceFeature.TODO_TASK]], [[]]])(
    "makes a workspace with only the features %j",
    async (flags) => {
      await expectPost(page.action, {
        path: PATH,
        form: { ...FORM, workspaceFeatureFlags: flags },
        calls: "application.initCreateWorkspace",
        with: expect.objectContaining({ feature_flags: flags }),
        returns: { recovery_token: null },
        to: "/app/workspace",
      });
    },
  );

  it("goes straight to the workspace for one who signed up without a password", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: FORM,
      calls: "application.initCreateWorkspace",
      with: expect.anything(),
      returns: { recovery_token: null },
      to: "/app/workspace",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.application.initCreateWorkspace.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await page.action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the page that makes the first workspace, shown", () => {
  const LOADED = {
    defaultWorkspaceName: "Work",
    defaultRootAspectName: "Life",
    defaultFirstScheduleStreamName: "Main",
    workspaceFeatureFlagControls: {
      controls: {
        ...Object.fromEntries(
          Object.values(WorkspaceFeature).map((f) => [f, FeatureControl.USER]),
        ),
      },
    },
    defaultWorkspaceFeatureFlags: Object.fromEntries(
      Object.values(WorkspaceFeature).map((f) => [
        f,
        f === WorkspaceFeature.CHORES,
      ]),
    ),
  };

  it("asks for the workspace, then for the apps, and posts both at the end", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: LOADED,
      action: posts.action,
    });

    await screen.findByRole("combobox", { name: "Your Timezone" });
    expect(screen.queryByRole("button", { name: "Create" })).toBeNull();
    expect(screen.queryByRole("checkbox", { name: "Chores" })).toBeNull();
    await user.click(screen.getByRole("button", { name: "Next" }));

    await user.click(await screen.findByRole("checkbox", { name: "Calendar" }));
    expect(
      screen.queryByRole("combobox", { name: "Your Timezone" }),
    ).toBeNull();
    expect(posts.all).toEqual([]);
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "create",
        workspaceName: "Work",
        workspaceRootAspectName: "Life",
        workspaceFirstScheduleStreamName: "Main",
        workspaceFeatureFlags: [
          WorkspaceFeature.SCHEDULE,
          WorkspaceFeature.CHORES,
        ],
      });
  });

  it("keeps the apps picked when going back and forth", async () => {
    const { user } = renderRoute(page, { path: PATH, loaderData: LOADED });

    await user.click(await screen.findByRole("button", { name: "Next" }));
    await user.click(await screen.findByRole("checkbox", { name: "Habits" }));
    await user.click(screen.getByRole("button", { name: "Back" }));
    expect(
      await screen.findByRole("combobox", { name: "Your Timezone" }),
    ).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Next" }));

    expect(
      await screen.findByRole("checkbox", { name: "Habits" }),
    ).toBeChecked();
  });

  it("links to what each app does, without leaving the page", async () => {
    const { user } = renderRoute(page, { path: PATH, loaderData: LOADED });

    await user.click(await screen.findByRole("button", { name: "Next" }));
    const link = await screen.findByRole("link", {
      name: "what each app does",
    });

    expect(link).toHaveAttribute("href", "https://docs.example/concepts/apps");
    expect(link).toHaveAttribute("target", "_blank");
  });

  it("does not ask for names, which have defaults", async () => {
    renderRoute(page, { path: PATH, loaderData: LOADED });

    await screen.findByRole("button", { name: "Next" });

    expect(screen.queryByText("Advanced")).toBeNull();
    expect(screen.queryByText("Workspace Name")).toBeNull();
    expect(screen.queryByText("Root Aspect Name")).toBeNull();
    expect(screen.queryByText("First Schedule Stream Name")).toBeNull();
  });

  it.each([
    ["the workspace", "/timezone", "Next"],
    ["the apps", "/feature_flags", "Create"],
  ])(
    "says what is wrong with %s on the page it is on",
    async (_, field, button) => {
      const { user } = renderRoute(page, {
        path: PATH,
        loaderData: LOADED,
        action: recordPosts({
          theType: "some-error-no-data",
          globalError: null,
          fieldErrors: { [field]: "Not this one." },
        }).action,
      });

      await user.click(await screen.findByRole("button", { name: "Next" }));
      await user.click(await screen.findByRole("button", { name: "Create" }));

      const message = await screen.findByText("Not this one.");
      expect(await screen.findByRole("button", { name: button })).toBeTruthy();
      expect(message).toBeVisible();
    },
  );

  it("says what is wrong overall without leaving the apps", async () => {
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: LOADED,
      action: recordPosts({
        theType: "some-error-no-data",
        globalError: "Something is off.",
        fieldErrors: {},
      }).action,
    });

    await user.click(await screen.findByRole("button", { name: "Next" }));
    await user.click(await screen.findByRole("button", { name: "Create" }));

    expect(await screen.findByText("Something is off.")).toBeTruthy();
    expect(screen.getByRole("button", { name: "Create" })).toBeTruthy();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error creating the workspace! Please try again!",
  });
});
