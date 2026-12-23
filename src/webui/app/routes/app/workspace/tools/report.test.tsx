// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { loader } from "~/routes/app/workspace/tools/report";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/tools/report";

describe("the report tool", () => {
  it("shows no report until the day and the periods are picked", async () => {
    expect(
      await loader(loaderArgs(`${PATH}?today=2026-06-15&period=weekly`)),
    ).toEqual({
      theType: "no-error-some-data",
      data: { report: undefined },
    });
    expect(apiClient.report.report).not.toHaveBeenCalled();
  });

  it.each([
    [RecurringTaskPeriod.DAILY, RecurringTaskPeriod.DAILY],
    ["none", undefined],
  ])("makes the report broken down by %s", async (breakdownPeriod, sent) => {
    apiClient.application.getSummaries.mockResolvedValue({
      aspects: [{ ref_id: "a" }],
      goals: [{ ref_id: "g" }],
    } as never);
    apiClient.report.report.mockResolvedValue({ period_result: {} } as never);

    expect(
      await loader(
        loaderArgs(
          `${PATH}?today=2026-06-15&period=weekly&breakdownPeriod=${breakdownPeriod}`,
        ),
      ),
    ).toEqual({
      theType: "no-error-some-data",
      data: {
        allAspects: [{ ref_id: "a" }],
        allGoals: [{ ref_id: "g" }],
        report: { period_result: {} },
      },
    });
    expect(apiClient.report.report).toHaveBeenCalledWith({
      today: "2026-06-15",
      period: RecurringTaskPeriod.WEEKLY,
      breakdown_period: sent,
    });
  });
});
