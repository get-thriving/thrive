import type { ADate, Timezone, WidgetGeometry } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { ScheduleDailyWidget } from "#/core/apps/calendar/component/schedule-daily-widget";
import {
  anInDayEventEntry,
  calendarEntriesOf,
} from "#/core/apps/calendar/testing/calendar";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

describe("ScheduleDailyWidget", () => {
  it("lists what is left of the day", async () => {
    renderWithProviders(
      <ScheduleDailyWidget
        rightNow={DateTime.fromISO("2026-06-15T09:00:00Z")}
        timezone={"UTC" as Timezone}
        topLevelInfo={makeTopLevelInfo()}
        geometry={{} as WidgetGeometry}
        calendar={{
          period: RecurringTaskPeriod.DAILY,
          periodStartDate: "2026-06-15" as ADate,
          periodEndDate: "2026-06-15" as ADate,
          entries: calendarEntriesOf([
            anInDayEventEntry("5", "Dentist", "2026-06-15", "08:00", 30),
            anInDayEventEntry("6", "Yoga", "2026-06-15", "18:00", 60),
          ]),
        }}
      />,
    );

    expect(await screen.findByText("Viewing 15 Jun 2026")).toBeTruthy();
    expect(screen.getByText(/Yoga/u)).toBeTruthy();
    expect(screen.queryByText(/Dentist/u)).toBeNull();
  });
});
