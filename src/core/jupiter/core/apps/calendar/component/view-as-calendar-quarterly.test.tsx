import type { ADate, Timezone } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { ViewAsCalendarQuarterly } from "#/core/apps/calendar/component/view-as-calendar-quarterly";
import { someCalendarStats } from "#/core/apps/calendar/testing/calendar";
import { renderWithProviders } from "#/core/testing/render";

/** The weeks of a quarter, as the WebAPI counts them: the first from the
 * quarter's first day, the rest from each Monday after it. */
function weeksOf(quarterStart: string, quarterEnd: string) {
  const weeks = [];
  let day = DateTime.fromISO(quarterStart);
  while (day <= DateTime.fromISO(quarterEnd)) {
    weeks.push(
      someCalendarStats(RecurringTaskPeriod.WEEKLY, day.toISODate()!, {
        habit_cnt: weeks.length,
      }),
    );
    day = day.endOf("week").plus({ days: 1 }).startOf("day");
  }
  return weeks;
}

function showQuarter(quarterStart: string, quarterEnd: string) {
  return renderWithProviders(
    <ViewAsCalendarQuarterly
      rightNow={DateTime.fromISO(`${quarterStart}T09:00:00Z`)}
      today={quarterStart as ADate}
      timezone={"UTC" as Timezone}
      period={RecurringTaskPeriod.QUARTERLY}
      periodStartDate={quarterStart as ADate}
      periodEndDate={quarterEnd as ADate}
      stats={{
        subperiod: RecurringTaskPeriod.WEEKLY,
        per_subperiod: weeksOf(quarterStart, quarterEnd),
      }}
      calendarLocation=""
      isAdding={false}
    />,
  );
}

function placeOf(label: string): [string, string] {
  const cell = screen.getByRole("heading", { name: label }).parentElement!
    .parentElement!;
  const style = getComputedStyle(cell);
  return [style.gridRowStart, style.gridColumnStart];
}

describe("ViewAsCalendarQuarterly", () => {
  it("lays out a row a month, of its weeks", async () => {
    showQuarter("2026-04-01", "2026-06-30");

    expect(await screen.findByText("Viewing Q2 2026")).toBeTruthy();
    expect(screen.getByRole("link", { name: "Apr" }).getAttribute("href")).toBe(
      "/app/workspace/calendar?date=2026-04-01&period=monthly&view=calendar",
    );
    expect(placeOf("Week 14")).toEqual(["2", "w1"]);
    expect(placeOf("Week 18")).toEqual(["2", "w5"]);
    // The week of 1 May started in April, and is shown there.
    expect(placeOf("Week 19")).toEqual(["3", "w2"]);
    expect(placeOf("Week 23")).toEqual(["4", "w1"]);
  });

  it("starts January at its first week, though it is the last of the year before", async () => {
    // 1 January 2027 is a Friday, in ISO week 53 of 2026.
    showQuarter("2027-01-01", "2027-03-31");

    await screen.findByText("Viewing Q1 2027");
    expect(placeOf("Week 53")).toEqual(["2", "w1"]);
    expect(placeOf("Week 1")).toEqual(["2", "w2"]);
    expect(placeOf("Week 5")).toEqual(["3", "w1"]);
  });

  it("shows December's last week, though ISO counts it in the next year", async () => {
    // 29 December 2025 is in ISO week 1 of 2026.
    showQuarter("2025-10-01", "2025-12-31");

    await screen.findByText("Viewing Q4 2025");
    expect(placeOf("Week 52")).toEqual(["4", "w4"]);
    expect(placeOf("Week 1")).toEqual(["4", "w5"]);
  });

  it("finds room for a month that spans six weeks", async () => {
    // 1 August 2027 is a Sunday, so its 31 days touch six weeks. Its first
    // week started in July, and is shown there.
    showQuarter("2027-07-01", "2027-09-30");

    await screen.findByText("Viewing Q3 2027");
    expect(placeOf("Week 30")).toEqual(["2", "w5"]);
    expect(placeOf("Week 31")).toEqual(["3", "w2"]);
    expect(placeOf("Week 35")).toEqual(["3", "w6"]);
  });
});
