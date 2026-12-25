import type { ADate, Timezone, WidgetGeometry } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { CalendarDailyWidget } from "#/core/apps/calendar/component/calendar-daily-widget";
import {
  anInDayEventEntry,
  calendarEntriesOf,
} from "#/core/apps/calendar/testing/calendar";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

describe("CalendarDailyWidget", () => {
  it("draws the day's calendar, with its events", async () => {
    renderWithProviders(
      <CalendarDailyWidget
        rightNow={DateTime.fromISO("2026-06-15T09:00:00Z")}
        timezone={"UTC" as Timezone}
        topLevelInfo={makeTopLevelInfo()}
        geometry={{} as WidgetGeometry}
        calendar={{
          period: RecurringTaskPeriod.DAILY,
          periodStartDate: "2026-06-15" as ADate,
          periodEndDate: "2026-06-15" as ADate,
          entries: calendarEntriesOf([
            anInDayEventEntry("6", "Yoga", "2026-06-15", "18:00", 60),
          ]),
        }}
      />,
    );

    expect(
      (await screen.findByRole("link", { name: /Yoga/u })).getAttribute("href"),
    ).toBe("/app/workspace/calendar/schedule/event-in-day/6");
  });
});
