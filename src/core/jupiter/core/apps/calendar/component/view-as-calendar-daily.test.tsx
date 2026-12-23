import type { ADate, Timezone } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import type { ComponentProps } from "react";
import { describe, expect, it } from "vitest";

import { ViewAsCalendarDaily } from "#/core/apps/calendar/component/view-as-calendar-daily";
import {
  aFullDaysEventEntry,
  anInDayEventEntry,
  calendarEntriesOf,
} from "#/core/apps/calendar/testing/calendar";
import { renderWithProviders } from "#/core/testing/render";

type Props = ComponentProps<typeof ViewAsCalendarDaily>;

function show(overrides: Partial<Props> = {}) {
  return renderWithProviders(
    <ViewAsCalendarDaily
      rightNow={DateTime.fromISO("2026-06-15T09:00:00Z")}
      today={"2026-06-15" as ADate}
      timezone={"UTC" as Timezone}
      period={RecurringTaskPeriod.DAILY}
      periodStartDate={"2026-06-15" as ADate}
      periodEndDate={"2026-06-15" as ADate}
      entries={calendarEntriesOf(
        [
          anInDayEventEntry("5", "Dentist", "2026-06-15", "10:00", 60),
          anInDayEventEntry("6", "Yoga", "2026-06-16", "10:00", 60),
        ],
        [aFullDaysEventEntry("7", "Conference", "2026-06-14", 3)],
      )}
      calendarLocation=""
      isAdding={false}
      {...overrides}
    />,
    { path: "/app/workspace/calendar" },
  );
}

describe("ViewAsCalendarDaily", () => {
  it("shows the events of the day, linking to each", async () => {
    show();

    expect(await screen.findByText("Jun")).toBeTruthy();
    expect(screen.getByText("2026")).toBeTruthy();
    expect(
      screen.getByRole("link", { name: /Dentist/u }).getAttribute("href"),
    ).toBe("/app/workspace/calendar/schedule/event-in-day/5");
    expect(
      screen.getByRole("link", { name: /Conference/u }).getAttribute("href"),
    ).toBe("/app/workspace/calendar/schedule/event-full-days/7");
    expect(screen.queryByText(/Yoga/u)).toBeNull();
  });

  it("folds away the full days events past the first three", async () => {
    const { user } = show({
      entries: calendarEntriesOf(
        [],
        ["Conference", "Retreat", "Festival", "Move"].map((name, i) =>
          aFullDaysEventEntry(`${7 + i}`, name, "2026-06-15", 1),
        ),
      ),
    });

    await user.click(await screen.findByRole("button", { name: "Show More" }));
    expect(screen.getByText(/Move/u)).toBeTruthy();
    await user.click(screen.getByRole("button", { name: "Show Less" }));
    expect(screen.queryByText(/Move/u)).toBeNull();
    expect(screen.getByText(/Festival/u)).toBeTruthy();
  });
});
