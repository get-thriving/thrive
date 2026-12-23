// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { saveRecoveryToken } from "@jupiter/core/auth/recovery-token.server";

import { loader } from "~/routes/app/lifecycle/util/local/show-recovery-token";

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

const PATH = "/app/lifecycle/util/local/show-recovery-token";

function signedIn(workspace: unknown = { ref_id: "w" }) {
  apiClient.application.loadTopLevelInfo.mockResolvedValue({
    user: { ref_id: "ada", verified: true },
    workspace,
  } as never);
}

async function withCookie(token: string) {
  const args = loaderArgs(PATH);
  args.request.headers.set(
    "Cookie",
    (await saveRecoveryToken(token, true)).split(";")[0],
  );
  return args;
}

describe("the page that shows a recovery token", () => {
  it("shows the token the action handed it", async () => {
    signedIn();

    expect(await loader(await withCookie("rt-123"))).toEqual({
      recoveryToken: "rt-123",
    });
  });

  it("does not take a token from the address", async () => {
    signedIn();

    const result = await loader(loaderArgs(`${PATH}?recoveryToken=rt-123`));

    expect(locationOf(result)).toBe("/app/workspace");
  });

  it("sends one without a workspace to make one first", async () => {
    signedIn(null);

    expect(locationOf(await loader(await withCookie("rt-123")))).toBe(
      "/app/lifecycle/init/create-workspace",
    );
  });
});
