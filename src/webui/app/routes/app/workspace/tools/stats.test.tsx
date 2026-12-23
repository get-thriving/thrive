// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { SyncTarget } from "@jupiter/webapi-client";

import { action, loader } from "~/routes/app/workspace/tools/stats";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/tools/stats";

describe("the stats tool", () => {
  it("loads what stats may be computed for and the past runs", async () => {
    apiClient.application.getSummaries.mockResolvedValue({
      habits: [],
    } as never);
    apiClient.stats.statsLoadRuns.mockResolvedValue({
      entries: [{ ref_id: "r" }],
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({
      summaries: { habits: [] },
      loadRuns: [{ ref_id: "r" }],
    });
  });

  it("computes the stats for what was picked", async () => {
    apiClient.stats.statsDo.mockResolvedValue({} as never);

    expect(
      await action(
        actionArgs(PATH, {
          today: "2026-06-15",
          statsTargets: `${SyncTarget.HABITS},${SyncTarget.BIG_PLANS}`,
          filterHabitRefIds: "h",
          filterBigPlanRefIds: "",
          filterJournalRefIds: "j1,j2",
        }),
      ),
    ).toEqual({ theType: "no-error-no-data" });
    expect(apiClient.stats.statsDo).toHaveBeenCalledWith({
      stats_targets: [SyncTarget.HABITS, SyncTarget.BIG_PLANS],
      today: "2026-06-15",
      filter_habit_ref_ids: ["h"],
      filter_big_plan_ref_ids: undefined,
      filter_journal_ref_ids: ["j1", "j2"],
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.stats.statsDo.mockRejectedValue(
      makeApiError(422, validationErrorBody("today", "Not a date")),
    );

    expect(await action(actionArgs(PATH, { today: "x" }))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
