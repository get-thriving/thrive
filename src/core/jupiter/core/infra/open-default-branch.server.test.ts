// @vitest-environment node
import { AppDistribution, AppPlatform, AppShell } from "@jupiter/webapi-client";
import type { ApiClient } from "@jupiter/webapi-client";
import { beforeEach, describe, expect, it, vi } from "vitest";

import { loadFrontDoorInfo } from "#/core/frontdoor.server";
import { openDefaultBranch } from "#/core/infra/open-default-branch.server";
import { apiClient } from "#/core/testing/fake-api-client";
import { aUser } from "#/core/users/testing/user";

vi.mock("#/core/config-server", () => ({
  GLOBAL_PROPERTIES: { version: "1.0.0" },
}));
vi.mock("#/core/frontdoor.server", () => ({ loadFrontDoorInfo: vi.fn() }));

const TRUNK = "/app/workspace/apps/journals";

function request(path: string, dest = "document"): Request {
  return new Request(`http://x${path}`, {
    headers: { "Sec-Fetch-Dest": dest },
  });
}

function onA(appPlatform: AppPlatform) {
  vi.mocked(loadFrontDoorInfo).mockResolvedValue({
    clientVersion: "1.0.0",
    appShell: AppShell.BROWSER,
    appPlatform,
    appDistribution: AppDistribution.WEB,
  });
}

async function opened(
  req: Request,
  pick: (today: string, userRefId: string) => string | undefined = () =>
    `${TRUNK}/7`,
) {
  try {
    await openDefaultBranch(
      req,
      apiClient as unknown as ApiClient,
      TRUNK,
      pick,
    );
  } catch (thrown) {
    return (thrown as Response).headers.get("Location");
  }
  return null;
}

describe("openDefaultBranch", () => {
  beforeEach(() => {
    onA(AppPlatform.DESKTOP_MACOS);
    apiClient.application.loadTopLevelInfo.mockResolvedValue({
      user: aUser(),
    } as never);
  });

  it("opens the entry the list picks, keeping its filters", async () => {
    const pick = vi.fn(() => `${TRUNK}/7`);

    expect(await opened(request(`${TRUNK}/?q=1`), pick)).toBe(`${TRUNK}/7?q=1`);
    expect(pick).toHaveBeenCalledWith(expect.any(String), "1");
  });

  it("leaves the list alone when it picks nothing", async () => {
    expect(
      await opened(
        request(TRUNK),
        vi.fn(() => undefined),
      ),
    ).toBeNull();
  });

  it("does nothing for a fetch, an entry, or a phone", async () => {
    expect(await opened(request(TRUNK, "empty"))).toBeNull();
    expect(await opened(request(`${TRUNK}/3`))).toBeNull();
    onA(AppPlatform.MOBILE_IOS);
    expect(await opened(request(TRUNK))).toBeNull();
  });

  it("does nothing without a user", async () => {
    apiClient.application.loadTopLevelInfo.mockResolvedValue({} as never);

    expect(await opened(request(TRUNK))).toBeNull();
  });
});
