// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { AppDistribution, AppPlatform, AppShell } from "@jupiter/webapi-client";
import { AUTH_TOKEN_NAME } from "@jupiter/core/infra/names";
import { frontDoorCookie } from "@jupiter/core/frontdoor.server";

import { loader } from "~/routes/frontdoor";
import { commitSession, getSession } from "~/sessions";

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

const QUERY = `clientVersion=1.2.3&appShell=${AppShell.DESKTOP_ELECTRON}&appPlatform=${AppPlatform.DESKTOP_MACOS}&appDistribution=${AppDistribution.MAC_WEB}`;

async function enter(signedIn: boolean) {
  const session = await getSession(null);
  if (signedIn) {
    session.set(AUTH_TOKEN_NAME, { auth_token_str: "t" });
  }
  const args = loaderArgs(`/frontdoor?${QUERY}`);
  args.request.headers.set(
    "Cookie",
    (await commitSession(session)).split(";")[0],
  );
  return (await loader(args)) as Response;
}

async function savedInfo(response: Response) {
  return await frontDoorCookie.parse(response.headers.get("Set-Cookie"));
}

describe("the front door the shells come in by", () => {
  it("sends one signed in on to the workspace, keeping what the shell said", async () => {
    apiClient.application.loadTopLevelInfo.mockResolvedValue({
      user: { ref_id: "ada" },
    } as never);

    const response = await enter(true);

    expect(locationOf(response)).toBe(
      "/frontdoor-redirect-hack-workspace.html",
    );
    expect(await savedInfo(response)).toMatchObject({
      clientVersion: "1.2.3",
      appShell: AppShell.DESKTOP_ELECTRON,
    });
  });

  it("sends one whose session has gone on to sign in", async () => {
    apiClient.application.loadTopLevelInfo.mockResolvedValue({} as never);

    expect(locationOf(await enter(true))).toBe(
      "/frontdoor-redirect-hack-init.html",
    );
  });

  it("sends one not signed in on to sign in, keeping what the shell said", async () => {
    const response = await enter(false);

    expect(locationOf(response)).toBe("/frontdoor-redirect-hack-init.html");
    expect(await savedInfo(response)).toMatchObject({
      appDistribution: AppDistribution.MAC_WEB,
    });
    expect(apiClient.application.loadTopLevelInfo).not.toHaveBeenCalled();
  });
});
