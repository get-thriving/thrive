// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { RecurringTaskPeriod, SyncTarget } from "@jupiter/webapi-client";

import { action, loader } from "~/routes/app/workspace/tools/gen";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/tools/gen";

describe("the task generation tool", () => {
  it("loads what tasks may be made for and the past runs", async () => {
    apiClient.application.getSummaries.mockResolvedValue({
      habits: [],
    } as never);
    apiClient.gen.genLoadRuns.mockResolvedValue({ entries: [] } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({
      summaries: { habits: [] },
      loadRuns: { entries: [] },
    });
    expect(apiClient.application.getSummaries).toHaveBeenCalledWith({
      include_aspects: true,
      include_habits: true,
      include_chores: true,
      include_metrics: true,
      include_persons: true,
    });
  });

  it("makes the tasks for what was picked", async () => {
    apiClient.gen.genDo.mockResolvedValue({} as never);

    expect(
      await action(
        actionArgs(PATH, {
          gen_even_if_not_modified: "on",
          today: "2026-06-15",
          gen_targets: SyncTarget.HABITS,
          period: `${RecurringTaskPeriod.DAILY},${RecurringTaskPeriod.WEEKLY}`,
          filter_aspect_ref_ids: "",
          filter_habit_ref_ids: "h1,h2",
          filter_chore_ref_ids: "",
          filter_metric_ref_ids: "",
          filter_person_ref_ids: "",
        }),
      ),
    ).toEqual({ theType: "no-error-no-data" });
    expect(apiClient.gen.genDo).toHaveBeenCalledWith({
      gen_even_if_not_modified: true,
      today: "2026-06-15",
      gen_targets: [SyncTarget.HABITS],
      period: [RecurringTaskPeriod.DAILY, RecurringTaskPeriod.WEEKLY],
      filter_aspect_ref_ids: undefined,
      filter_habit_ref_ids: ["h1", "h2"],
      filter_chore_ref_ids: undefined,
      filter_metric_ref_ids: undefined,
      filter_person_ref_ids: undefined,
    });
  });

  it("makes them for today and everything when nothing is picked", async () => {
    apiClient.gen.genDo.mockResolvedValue({} as never);

    await action(actionArgs(PATH, { today: "" }));

    expect(apiClient.gen.genDo).toHaveBeenCalledWith({
      gen_even_if_not_modified: false,
      today: undefined,
      gen_targets: undefined,
      period: undefined,
      filter_aspect_ref_ids: undefined,
      filter_habit_ref_ids: undefined,
      filter_chore_ref_ids: undefined,
      filter_metric_ref_ids: undefined,
      filter_person_ref_ids: undefined,
    });
  });
});
