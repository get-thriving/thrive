// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { Hosting } from "@jupiter/webapi-client";

import {
  createWorkspaceUrl,
  emailVerificationVerifyUrl,
  redirectForEmailVerificationPage,
  redirectForLifecycleState,
  signUpNav,
  signUpUrl,
} from "~/routes/app/lifecycle/lifecycle-redirects.server";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

function info(overrides: Record<string, unknown>) {
  return {
    hosting: Hosting.HOSTED_GLOBAL,
    needs_first_user: false,
    ...overrides,
  } as never;
}

const VERIFIED = { verified: true };
const UNVERIFIED = { verified: false };
const WORKSPACE = { ref_id: "w" };

describe("where the lifecycle pages send one", () => {
  it.each([
    [Hosting.HOSTED_GLOBAL, false, "/app/lifecycle/init/local/create-user"],
    [Hosting.SELF_HOSTED, true, "/app/lifecycle/init/local/create-first-user"],
    [Hosting.SELF_HOSTED, false, "/app/lifecycle/login/local/login"],
  ])(
    "signs up on %s with the first user needed %s at %s",
    (hosting, needs, path) => {
      expect(signUpUrl({ hosting, needs_first_user: needs })).toBe(path);
    },
  );

  it("offers no sign up on a self-hosted instance that has its first user", () => {
    expect(
      signUpNav({ hosting: Hosting.SELF_HOSTED, needs_first_user: false }),
    ).toBeNull();
    expect(
      signUpNav({ hosting: Hosting.HOSTED_GLOBAL, needs_first_user: false }),
    ).toEqual({
      text: "New Workspace",
      link: "/app/lifecycle/init/local/create-user",
    });
  });

  it.each([
    ["no one", {}, "/app/lifecycle/init/local/create-user"],
    ["one not verified", { user: UNVERIFIED }, emailVerificationVerifyUrl()],
    [
      "one with a workspace",
      { user: VERIFIED, workspace: WORKSPACE },
      "/app/workspace",
    ],
    ["one without a workspace", { user: VERIFIED }, createWorkspaceUrl()],
  ])("sends %s on from the lifecycle", (_who, state, to) => {
    expect(locationOf(redirectForLifecycleState(info(state)))).toBe(to);
  });

  it.each([
    ["no one", {}, "/app/lifecycle/init/local/create-user"],
    [
      "one with a workspace",
      { user: VERIFIED, workspace: WORKSPACE },
      "/app/workspace",
    ],
    ["one without a workspace", { user: VERIFIED }, createWorkspaceUrl()],
  ])("sends %s away from verifying an email", (_who, state, to) => {
    expect(locationOf(redirectForEmailVerificationPage(info(state)))).toBe(to);
  });

  it("keeps one not verified on the page that verifies them", () => {
    expect(
      redirectForEmailVerificationPage(info({ user: UNVERIFIED })),
    ).toBeNull();
  });
});
