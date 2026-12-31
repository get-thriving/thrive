import type { ADate, Timezone } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { ViewAsCalendarWeekly } from "#/core/apps/calendar/component/view-as-calendar-weekly";
import {
  aFullDaysEventEntry,
  anInDayEventEntry,
  calendarEntriesOf,
} from "#/core/apps/calendar/testing/calendar";
import { renderWithProviders } from "#/core/testing/render";

type Props = ComponentProps<typeof ViewAsCalendarWeekly>;

function show(overrides: Partial<Props> = {}) {
  return renderWithProviders(
    <ViewAsCalendarWeekly
      rightNow={DateTime.fromISO("2026-06-15T09:00:00Z")}
      today={"2026-06-15" as ADate}
      timezone={"UTC" as Timezone}
      period={RecurringTaskPeriod.WEEKLY}
      periodStartDate={"2026-06-15" as ADate}
      periodEndDate={"2026-06-21" as ADate}
      entries={calendarEntriesOf(
        [
          anInDayEventEntry("5", "Dentist", "2026-06-15", "10:00", 60),
          anInDayEventEntry("6", "Yoga", "2026-06-20", "18:00", 60),
        ],
        [aFullDaysEventEntry("7", "Conference", "2026-06-17", 1)],
      )}
      calendarLocation=""
      isAdding={false}
      {...overrides}
    />,
  );
}

describe("ViewAsCalendarWeekly", () => {
  it("draws a column a day of the week, with its events", async () => {
    show();

    expect(await screen.findByText("Jun")).toBeTruthy();
    for (const name of [/Dentist/u, /Yoga/u, /Conference/u]) {
      expect(screen.getByRole("link", { name })).toBeTruthy();
    }
  });

  it("can draw only some of the days", async () => {
    show({
      visibleDates: ["2026-06-15", "2026-06-16", "2026-06-17"] as ADate[],
    });

    expect(await screen.findByRole("link", { name: /Dentist/u })).toBeTruthy();
    expect(screen.getByRole("link", { name: /Conference/u })).toBeTruthy();
    expect(screen.queryByText(/Yoga/u)).toBeNull();
  });
});
