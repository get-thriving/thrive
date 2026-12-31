import type { ADate, Timezone } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { ViewAsScheduleMonthlyQuarterlyAndYearly } from "#/core/apps/calendar/component/view-as-schedule-monthly-quarterly-and-yearly";
import { someCalendarStats } from "#/core/apps/calendar/testing/calendar";
import { renderWithProviders } from "#/core/testing/render";

function show(period: RecurringTaskPeriod, periodStartDate: string) {
  return renderWithProviders(
    <ViewAsScheduleMonthlyQuarterlyAndYearly
      rightNow={DateTime.fromISO("2026-06-15T09:00:00Z")}
      today={"2026-06-15" as ADate}
      timezone={"UTC" as Timezone}
      period={period}
      periodStartDate={periodStartDate as ADate}
      periodEndDate={periodStartDate as ADate}
      stats={{
        subperiod: RecurringTaskPeriod.WEEKLY,
        per_subperiod: [
          someCalendarStats(RecurringTaskPeriod.WEEKLY, "2026-06-01", {
            chore_cnt: 2,
          }),
          someCalendarStats(RecurringTaskPeriod.WEEKLY, "2026-06-08"),
        ],
      }}
      calendarLocation=""
      isAdding={false}
    />,
  );
}

describe("ViewAsScheduleMonthlyQuarterlyAndYearly", () => {
  it("lists the counts of each subperiod, linking to its schedule", async () => {
    show(RecurringTaskPeriod.MONTHLY, "2026-06-01");

    expect(await screen.findByText("Viewing June 2026")).toBeTruthy();
    const rows = screen.getAllByRole("row") as HTMLTableRowElement[];
    expect(rows.map((row) => row.cells[0].textContent)).toEqual([
      "Jun-01",
      "Jun-08",
    ]);
    expect(rows[0].textContent).toContain("🧹 2 from chore");
    expect(rows[0].querySelector("a")!.getAttribute("href")).toBe(
      "/app/workspace/calendar?date=2026-06-01&period=weekly&view=schedule",
    );
  });

  it.each([
    [RecurringTaskPeriod.QUARTERLY, "2026-04-01", "Viewing Q2 2026", "Jun-01"],
    [RecurringTaskPeriod.YEARLY, "2026-01-01", "Viewing 2026", "Jun"],
  ])("names a %s period", async (period, start, title, firstRow) => {
    show(period, start);

    expect(await screen.findByText(title)).toBeTruthy();
    expect(
      (screen.getAllByRole("row")[0] as HTMLTableRowElement).cells[0]
        .textContent,
    ).toBe(firstRow);
  });
});
