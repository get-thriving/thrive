import type { ADate, Timezone } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { ViewAsCalendarMonthly } from "#/core/apps/calendar/component/view-as-calendar-monthly";
import {
  dailyStatsOfMonth,
  someCalendarStats,
} from "#/core/apps/calendar/testing/calendar";
import { renderWithProviders } from "#/core/testing/render";

function showMonth(monthStart: string, days: number) {
  const stats = dailyStatsOfMonth(monthStart, days);
  stats[0] = someCalendarStats(RecurringTaskPeriod.DAILY, monthStart, {
    schedule_event_in_day_cnt: 3,
  });
  return renderWithProviders(
    <ViewAsCalendarMonthly
      rightNow={DateTime.fromISO(`${monthStart}T09:00:00Z`)}
      today={monthStart as ADate}
      timezone={"UTC" as Timezone}
      period={RecurringTaskPeriod.MONTHLY}
      periodStartDate={monthStart as ADate}
      periodEndDate={monthStart as ADate}
      stats={{ subperiod: RecurringTaskPeriod.DAILY, per_subperiod: stats }}
      calendarLocation=""
      isAdding={false}
    />,
  );
}

/** Where in the grid the cell for the day of the month is: row, column. */
function placeOf(day: number): [string, string] {
  const label = screen.getAllByRole("heading", { name: `${day}` })[0];
  const cell = label.parentElement!.parentElement!;
  const style = getComputedStyle(cell);
  return [style.gridRowStart, style.gridColumnStart];
}

describe("ViewAsCalendarMonthly", () => {
  it("lays the days of the month out a week a row, Monday first", async () => {
    // June 2026 starts on a Monday.
    showMonth("2026-06-01", 30);

    expect(await screen.findByText("Viewing Jun 2026")).toBeTruthy();
    expect(placeOf(1)).toEqual(["2", "2"]);
    expect(placeOf(7)).toEqual(["2", "8"]);
    expect(placeOf(8)).toEqual(["3", "2"]);
    expect(placeOf(30)).toEqual(["6", "3"]);
  });

  it("links each day to its events, with their counts", async () => {
    showMonth("2026-06-01", 30);

    const links = await screen.findAllByRole("link");
    expect(links).toHaveLength(30);
    expect(links[0].getAttribute("href")).toBe(
      "/app/workspace/calendar?date=2026-06-01&period=daily&view=calendar",
    );
    expect(links[0].textContent).toContain("⌚ 3");
  });

  it("keeps the last days of a December in its last row", async () => {
    // 29 December 2025 is in the first ISO week of 2026.
    showMonth("2025-12-01", 31);

    await screen.findByText("Viewing Dec 2025");
    expect(placeOf(28)).toEqual(["5", "8"]);
    expect(placeOf(29)).toEqual(["6", "2"]);
  });

  it("keeps the first days of a January in its first row", async () => {
    // 1 January 2027 is a Friday, in ISO week 53 of 2026.
    showMonth("2027-01-01", 31);

    await screen.findByText("Viewing Jan 2027");
    expect(placeOf(1)).toEqual(["2", "6"]);
    expect(placeOf(4)).toEqual(["3", "2"]);
  });
});
