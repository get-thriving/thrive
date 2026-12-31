// @vitest-environment node
import { beforeEach, describe, expect, it, vi } from "vitest";
import { noErrorNoData } from "@jupiter/core/infra/action-result";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { makeTopLevelInfo } from "@jupiter/core/testing/top-level-info";
import { registerDevice } from "@jupiter/core/users/sub/device/register-device.server";

import * as page from "~/routes/app/workspace/core/devices/seen";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

vi.mock("@jupiter/core/users/sub/device/register-device.server", () => ({
  registerDevice: vi.fn(async () => null),
}));

vi.mock("~/logic/config.server", () => ({
  SERVICE_PROPERTIES: { sessionCookieSecure: true },
}));

const { user } = makeTopLevelInfo();

beforeEach(() => {
  apiClient.users.userLoad.mockResolvedValue({ user } as never);
});

describe("a page that is still used", () => {
  it("registers its device again, and keeps what it is told", async () => {
    vi.mocked(registerDevice).mockResolvedValueOnce("device=1");
    const args = actionArgs("/app/workspace/core/devices/seen", {});

    const { data, init } = await page.action(args);

    expect(registerDevice).toHaveBeenCalledWith(
      args.request,
      apiClient,
      user,
      true,
    );
    expect(data).toEqual(noErrorNoData());
    expect(init?.headers).toEqual({ "Set-Cookie": "device=1" });
  });

  it("sets nothing when another tab said so already", async () => {
    const { init } = await page.action(
      actionArgs("/app/workspace/core/devices/seen", {}),
    );

    expect(init).toBeNull();
  });
});
