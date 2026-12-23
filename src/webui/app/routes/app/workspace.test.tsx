// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { tagRequestWithIdentity } from "@jupiter/core/infra/telemetry/sentry/sentry-tags";

import { loader, shouldRevalidate } from "~/routes/app/workspace";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

vi.mock(
  "@jupiter/core/infra/telemetry/sentry/sentry-tags",
  async (importOriginal) => ({
    ...(await importOriginal<object>()),
    tagRequestWithIdentity: vi.fn(),
  }),
);

const PATH = "/app/workspace";
const USER = { ref_id: "ada", verified: true };
const WORKSPACE = { ref_id: "w" };

function revalidates(nextUrl: string, formAction?: string) {
  return shouldRevalidate({
    nextUrl: new URL(nextUrl, "http://localhost"),
    formAction,
  } as never);
}

describe("the workspace", () => {
  it.each([
    ["no one", {}, "/app/lifecycle/init/local/create-user"],
    [
      "one not verified",
      { user: { verified: false } },
      "/app/lifecycle/email-verification/verify",
    ],
    [
      "one without a workspace",
      { user: USER },
      "/app/lifecycle/init/create-workspace",
    ],
  ])("sends %s on in the lifecycle", async (_who, info, to) => {
    apiClient.application.loadTopLevelInfo.mockResolvedValue({
      hosting: "hosted-global",
      needs_first_user: false,
      ...info,
    } as never);

    expect(locationOf(await loader(loaderArgs(PATH)))).toBe(to);
  });

  it("loads what every page of the workspace needs", async () => {
    apiClient.application.loadTopLevelInfo.mockResolvedValue({
      user: USER,
      workspace: WORKSPACE,
      user_feature_flag_controls: { u: 1 },
      workspace_feature_flag_controls: { w: 1 },
      user_avatar_url: null,
      user_linked_auth_methods: ["local"],
      user_score_overview: { daily: 1 },
      access: { mode: "full" },
    } as never);
    apiClient.application.loadProgressReporterToken.mockResolvedValue({
      progress_reporter_token_ext: "prt",
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({
      tags: [{ ref_id: "t" }],
    } as never);
    apiClient.contacts.contactFind.mockResolvedValue({
      contacts: [{ ref_id: "c" }],
    } as never);
    apiClient.application.getSummaries.mockResolvedValue({
      access_invites: [{}, {}],
      access_requests: [{}],
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({
      userFeatureFlagControls: { u: 1 },
      workspaceFeatureFlagControls: { w: 1 },
      user: USER,
      userAvatarUrl: undefined,
      userLinkedAuthMethods: ["local"],
      userScoreOverview: { daily: 1 },
      access: { mode: "full" },
      workspace: WORKSPACE,
      allTags: [{ ref_id: "t" }],
      allContacts: [{ ref_id: "c" }],
      progressReporterToken: "prt",
      collaborationCount: 3,
    });
    expect(tagRequestWithIdentity).toHaveBeenCalledWith({
      userId: "ada",
      workspaceId: "w",
    });
  });

  it.each([
    ["/app/workspace/chores?invalidateTopLevel=true", undefined, true],
    [
      "/app/workspace/chores",
      "/app/workspace/core/collaboration/invites",
      true,
    ],
    ["/app/workspace/chores", "/app/workspace/core/access/a", true],
    ["/app/workspace/chores", "/app/workspace/chores/c", false],
    ["/app/workspace/chores", undefined, false],
  ])("loads again for %s after %s: %s", (nextUrl, formAction, expected) => {
    expect(revalidates(nextUrl, formAction)).toBe(expected);
  });
});
