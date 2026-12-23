// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost, locationOf } from "@jupiter/core/testing/route-cases";
import { WorkspaceFeature } from "@jupiter/webapi-client";

import { action, loader } from "~/routes/app/lifecycle/init/create-workspace";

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

    expect(await loader(loaderArgs(PATH))).toEqual({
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

    expect(locationOf(await loader(loaderArgs(PATH)))).toMatch(to);
  });

  it("makes the workspace and shows the recovery token, out of the address", async () => {
    const result = (await expectPost(action, {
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

    expect(result.headers.get("Set-Cookie")).toMatch(
      /^_jupiter_recovery_token=/u,
    );
  });

  it.each([[[WorkspaceFeature.TODO_TASK]], [[]]])(
    "makes a workspace with only the features %j",
    async (flags) => {
      await expectPost(action, {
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
    await expectPost(action, {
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

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
