// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { SyncTarget } from "@jupiter/webapi-client";

import { action, loader } from "~/routes/app/workspace/tools/gc";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/tools/gc";

describe("the garbage collection tool", () => {
  it("lists the past runs", async () => {
    apiClient.gc.gCLoadRuns.mockResolvedValue({
      entries: [{ ref_id: "r" }],
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual([{ ref_id: "r" }]);
  });

  it.each([
    [
      `${SyncTarget.CHORES},${SyncTarget.HABITS}`,
      [SyncTarget.CHORES, SyncTarget.HABITS],
    ],
    ["", undefined],
  ])("collects the garbage of %j", async (gcTargets, sent) => {
    apiClient.gc.gCDo.mockResolvedValue({} as never);

    expect(await action(actionArgs(PATH, { gcTargets }))).toEqual({
      theType: "no-error-no-data",
    });
    expect(apiClient.gc.gCDo).toHaveBeenCalledWith({ gc_targets: sent });
  });

  it("refuses what is not a target", async () => {
    await expect(
      action(actionArgs(PATH, { gcTargets: "nope" })),
    ).rejects.toMatchObject({
      status: 400,
    });
  });
});
