import type { ADate, Timezone } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { ViewAsCalendarYearly } from "#/core/apps/calendar/component/view-as-calendar-yearly";
import { someCalendarStats } from "#/core/apps/calendar/testing/calendar";
import { renderWithProviders } from "#/core/testing/render";

describe("ViewAsCalendarYearly", () => {
  it("shows a row a quarter, of its months and their counts", async () => {
    renderWithProviders(
      <ViewAsCalendarYearly
        rightNow={DateTime.fromISO("2026-06-15T09:00:00Z")}
        today={"2026-06-15" as ADate}
        timezone={"UTC" as Timezone}
        period={RecurringTaskPeriod.YEARLY}
        periodStartDate={"2026-01-01" as ADate}
        periodEndDate={"2026-12-31" as ADate}
        stats={{
          subperiod: RecurringTaskPeriod.MONTHLY,
          per_subperiod: Array.from({ length: 12 }, (_, i) =>
            someCalendarStats(
              RecurringTaskPeriod.MONTHLY,
              `2026-${String(i + 1).padStart(2, "0")}-01`,
              { vacation_cnt: i },
            ),
          ),
        }}
        calendarLocation=""
        isAdding={false}
      />,
    );

    expect(await screen.findByText("Viewing 2026")).toBeTruthy();
    for (const [quarter, start] of [
      ["Q1", "01"],
      ["Q2", "04"],
      ["Q3", "07"],
      ["Q4", "10"],
    ]) {
      expect(
        screen.getByRole("link", { name: quarter }).getAttribute("href"),
      ).toBe(
        `/app/workspace/calendar?date=2026-${start}-01&period=quarterly&view=calendar`,
      );
    }
    const december = screen.getByRole("heading", {
      name: "Dec",
    }).parentElement!;
    expect(december.textContent).toContain("🌴 11");
    expect(december.querySelector("a")!.getAttribute("href")).toBe(
      "/app/workspace/calendar?date=2026-12-01&period=monthly&view=calendar",
    );
  });

  it("shows no events for a month the stats leave out", async () => {
    renderWithProviders(
      <ViewAsCalendarYearly
        rightNow={DateTime.fromISO("2026-06-15T09:00:00Z")}
        today={"2026-06-15" as ADate}
        timezone={"UTC" as Timezone}
        period={RecurringTaskPeriod.YEARLY}
        periodStartDate={"2026-01-01" as ADate}
        periodEndDate={"2026-12-31" as ADate}
        stats={{ subperiod: RecurringTaskPeriod.MONTHLY, per_subperiod: [] }}
        calendarLocation=""
        isAdding={false}
      />,
    );

    const march = (await screen.findByRole("heading", { name: "Mar" }))
      .parentElement!;
    expect(march.textContent).toContain("🌴 0");
  });
});
