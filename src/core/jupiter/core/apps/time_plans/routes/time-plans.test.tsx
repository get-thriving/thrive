// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import {
  loader,
  shouldRevalidate,
} from "#/core/apps/time_plans/routes/time-plans";
import { openDefaultBranch } from "#/core/infra/open-default-branch.server";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

vi.mock("#/core/infra/open-default-branch.server", () => ({
  openDefaultBranch: vi.fn(),
}));

const PATH = "/app/workspace/apps/time-plans";

function aTimePlan(refId: string, ownerRefId: string, rightNow: string) {
  return {
    time_plan: {
      ref_id: refId,
      period: RecurringTaskPeriod.WEEKLY,
      right_now: rightNow,
    },
    owner: { ref_id: ownerRefId },
  };
}

function withTimePlans(entries: unknown[]) {
  apiClient.timePlans.timePlanFind.mockResolvedValue({ entries } as never);
  apiClient.timePlans.timePlanLoadSettings.mockResolvedValue({
    periods: [],
  } as never);
  apiClient.tags.tagFind.mockResolvedValue({ tags: [] } as never);
}

describe("the time plans page", () => {
  it("loads the time plans, the settings and the tags", async () => {
    const entries = [aTimePlan("1", "ada", "2026-06-08")];
    withTimePlans(entries);

    expect(await loader(loaderArgs(PATH))).toEqual({
      entries,
      timePlanSettings: { periods: [] },
      allTags: [],
    });
  });

  it("opens the user's latest time plan", async () => {
    withTimePlans([
      aTimePlan("1", "ada", "2026-06-01"),
      aTimePlan("2", "ada", "2026-06-08"),
      aTimePlan("3", "bob", "2026-06-15"),
    ]);

    await loader(loaderArgs(PATH));
    const pick = vi.mocked(openDefaultBranch).mock.calls[0][3];

    expect(pick("2026-06-15" as never, "ada")).toBe(`${PATH}/2`);
  });

  it("opens nothing when there are no time plans", async () => {
    withTimePlans([]);

    await loader(loaderArgs(PATH));
    const pick = vi.mocked(openDefaultBranch).mock.calls[0][3];

    expect(pick("2026-06-15" as never, "ada")).toBeUndefined();
  });

  it("loads again after an action", () => {
    expect(
      shouldRevalidate({
        currentUrl: new URL(`http://localhost${PATH}/1`),
        nextUrl: new URL(`http://localhost${PATH}/1`),
        formMethod: "POST",
        defaultShouldRevalidate: true,
      } as never),
    ).toBe(true);
  });
});
