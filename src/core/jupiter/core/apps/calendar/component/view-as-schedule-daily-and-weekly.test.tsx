import type { ADate, Timezone } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { ViewAsScheduleDailyAndWeekly } from "#/core/apps/calendar/component/view-as-schedule-daily-and-weekly";
import {
  aFullDaysEventEntry,
  anInDayEventEntry,
  calendarEntriesOf,
} from "#/core/apps/calendar/testing/calendar";
import { renderWithProviders } from "#/core/testing/render";

type Props = ComponentProps<typeof ViewAsScheduleDailyAndWeekly>;

const ENTRIES = calendarEntriesOf(
  [
    anInDayEventEntry("5", "Dentist", "2026-06-15", "08:00", 30),
    anInDayEventEntry("6", "Yoga", "2026-06-15", "18:00", 60),
    anInDayEventEntry("8", "Lunch with Bob", "2026-06-17", "12:00", 60),
  ],
  [aFullDaysEventEntry("7", "Conference", "2026-06-17", 1)],
);

function show(overrides: Partial<Props> = {}) {
  return renderWithProviders(
    <ViewAsScheduleDailyAndWeekly
      rightNow={DateTime.fromISO("2026-06-15T09:00:00Z")}
      today={"2026-06-15" as ADate}
      timezone={"UTC" as Timezone}
      period={RecurringTaskPeriod.WEEKLY}
      periodStartDate={"2026-06-15" as ADate}
      periodEndDate={"2026-06-21" as ADate}
      entries={ENTRIES}
      calendarLocation=""
      isAdding={false}
      {...overrides}
    />,
  );
}

function rowTexts(): string[] {
  return screen.getAllByRole("row").map((row) => row.textContent ?? "");
}

describe("ViewAsScheduleDailyAndWeekly", () => {
  it("lists the week's events by day, the full days ones first", async () => {
    show();

    expect(
      await screen.findByText("Viewing W25 2026 from 15 Jun to 21 Jun"),
    ).toBeTruthy();
    const rows = rowTexts();
    expect(rows).toHaveLength(4);
    expect(rows[0]).toMatch(/^Jun-15.*Dentist/u);
    expect(rows[1]).toContain("Yoga");
    expect(rows[2]).toMatch(/^Jun-17.*Conference/u);
    expect(rows[3]).toContain("Lunch with Bob");
    expect(
      screen.getByRole("link", { name: /Dentist/u }).getAttribute("href"),
    ).toBe("/app/workspace/calendar/schedule/event-in-day/5");
  });

  it("lists a day's events without the day", async () => {
    show({
      period: RecurringTaskPeriod.DAILY,
      periodEndDate: "2026-06-15" as ADate,
    });

    expect(await screen.findByText("Viewing 15 Jun 2026")).toBeTruthy();
    expect(rowTexts()).toHaveLength(2);
    expect(rowTexts()[0]).not.toContain("Jun-15");
  });

  it("can leave out what has already started", async () => {
    show({
      period: RecurringTaskPeriod.DAILY,
      periodEndDate: "2026-06-15" as ADate,
      showOnlyFromRightNowIfDaily: true,
    });

    expect(await screen.findByText(/Yoga/u)).toBeTruthy();
    expect(screen.queryByText(/Dentist/u)).toBeNull();
  });
});
