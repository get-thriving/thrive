import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute, routeState } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  untilSettled,
} from "@jupiter/core/testing/route-page";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { anAspect } from "@jupiter/core/apps/life_plan/testing/life-plan";
import { aReport } from "@jupiter/core/report/testing/report";

import * as page from "~/routes/app/workspace/tools/report";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/tools/report";

describe("the report tool", () => {
  it("shows no report until the day and the periods are picked", async () => {
    expect(
      await page.loader(loaderArgs(`${PATH}?today=2026-06-15&period=weekly`)),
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
      await page.loader(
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

describe("the report tool, shown", () => {
  function periods(label: string) {
    return within(
      screen
        .getByText(label, { selector: "label" })
        .closest(".MuiFormControl-root") as HTMLElement,
    );
  }

  it("runs a monthly report, by week, for today, unless told otherwise", async () => {
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: {
        theType: "no-error-some-data",
        data: { report: undefined },
      },
    });

    expect(await screen.findByLabelText("Today")).toHaveValue("2026-06-15");
    expect(
      periods("Period").getByRole("button", { name: "Monthly" }),
    ).toHaveAttribute("aria-pressed", "true");
    expect(
      periods("Breakdown Period").getByRole("button", { name: "Weekly" }),
    ).toHaveAttribute("aria-pressed", "true");

    await user.click(screen.getByRole("button", { name: "Run Report" }));
    await untilSettled("today=2026-06-15");

    expect(routeState().search).toContain("period=monthly");
    expect(routeState().search).toContain("breakdownPeriod=weekly");
  });

  it("breaks a period down by the one under it, and a day by nothing", async () => {
    const { user } = renderRoute(page, {
      path: PATH,
      loaderData: {
        theType: "no-error-some-data",
        data: { report: undefined },
      },
    });

    await screen.findByLabelText("Today");
    await user.click(
      periods("Period").getByRole("button", { name: "Quarterly" }),
    );
    expect(
      periods("Breakdown Period").getByRole("button", { name: "Monthly" }),
    ).toHaveAttribute("aria-pressed", "true");

    await user.click(periods("Period").getByRole("button", { name: "Daily" }));
    expect(
      periods("Breakdown Period").getByRole("button", { name: "None" }),
    ).toHaveAttribute("aria-pressed", "true");

    await user.click(
      periods("Breakdown Period").getByRole("button", { name: "Weekly" }),
    );
    expect(
      periods("Breakdown Period").getByRole("button", { name: "Weekly" }),
    ).toHaveAttribute("aria-pressed", "true");
  });

  it("shows the report it ran, with the day and the periods it ran for", async () => {
    renderRoute(page, {
      path: `${PATH}?today=2026-06-10&period=weekly&breakdownPeriod=daily`,
      loaderData: {
        theType: "no-error-some-data",
        data: {
          allAspects: [anAspect("1", "Health", null)],
          allGoals: [],
          report: { period_result: aReport() },
        },
      },
    });

    expect(await screen.findByLabelText("Today")).toHaveValue("2026-06-10");
    expect(
      periods("Period").getByRole("button", { name: "Weekly" }),
    ).toHaveAttribute("aria-pressed", "true");
    expect(
      periods("Breakdown Period").getByRole("button", { name: "Daily" }),
    ).toHaveAttribute("aria-pressed", "true");
    expect(screen.getAllByText(/Inbox Tasks/).length).toBeGreaterThan(0);
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error: "There was an error running the report! Please try again!",
  });
});
