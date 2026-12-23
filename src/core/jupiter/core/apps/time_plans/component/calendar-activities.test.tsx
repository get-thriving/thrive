import type { ADate } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import type { ComponentProps } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import {
  anInDayEventEntry,
  calendarEntriesOf,
} from "#/core/apps/calendar/testing/calendar";
import { TimePlanCalendarActivities } from "#/core/apps/time_plans/component/calendar-activities";
import { PLAN } from "#/core/apps/time_plans/testing/plan-world";
import { TimePlanViewMode } from "#/core/apps/time_plans/view-mode";
import { OnAPhone } from "#/core/testing/on-a-phone";
import { renderWithProviders } from "#/core/testing/render";

type Props = ComponentProps<typeof TimePlanCalendarActivities>;

const ENTRIES = calendarEntriesOf([
  anInDayEventEntry("1", "Dentist", "2026-06-17", "10:00", 60),
  anInDayEventEntry("2", "Standup", "2026-06-19", "09:00", 30),
]);

function calendar(overrides: Partial<Props> = {}) {
  return (
    <TimePlanCalendarActivities
      timePlan={PLAN}
      periodStartDate={"2026-06-15" as ADate}
      periodEndDate={"2026-06-21" as ADate}
      entries={ENTRIES}
      timePlanActivities={[]}
      activityTimeEventBlocks={[]}
      activities={<p>The activities</p>}
      viewMode={TimePlanViewMode.CALENDAR}
      {...overrides}
    />
  );
}

describe("TimePlanCalendarActivities", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-06-17T08:00:00Z"));
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("puts the activities next to the week's calendar on a big screen", () => {
    renderWithProviders(calendar());

    expect(screen.getByText("The activities")).toBeTruthy();
    expect(screen.getByText(/Dentist/u)).toBeTruthy();
    expect(screen.getByText(/Standup/u)).toBeTruthy();
    expect(screen.queryByRole("tab")).toBeNull();
  });

  it("says when there are no events to show", () => {
    renderWithProviders(calendar({ entries: undefined }));

    expect(
      screen.getByText(
        "There are no calendar events to show for this time plan.",
      ),
    ).toBeTruthy();
  });

  it("gives the activities and the day tabs of their own on a phone, starting from today", async () => {
    const { user } = renderWithProviders(<OnAPhone>{calendar()}</OnAPhone>);

    expect(screen.getByText("The activities")).toBeTruthy();
    await user.click(screen.getByRole("tab", { name: "Day" }));

    expect(
      screen
        .getByRole("button", { name: "Wed 17 Jun" })
        .getAttribute("aria-pressed"),
    ).toBe("true");
    expect(screen.getByText(/Dentist/u)).toBeTruthy();
    expect(screen.queryByText(/Standup/u)).toBeNull();

    await user.click(screen.getByRole("button", { name: "Fri 19 Jun" }));

    expect(screen.getByText(/Standup/u)).toBeTruthy();
    expect(screen.queryByText(/Dentist/u)).toBeNull();
  });

  it("opens the day on a phone while an event is being added", () => {
    renderWithProviders(<OnAPhone>{calendar({ isAdding: true })}</OnAPhone>);

    expect(
      screen.getByRole("tab", { name: "Day" }).getAttribute("aria-selected"),
    ).toBe("true");
  });

  it("names the tab for the schedule when the events are listed", () => {
    renderWithProviders(
      <OnAPhone>
        {calendar({ viewMode: TimePlanViewMode.SCHEDULE_DAY })}
      </OnAPhone>,
    );

    expect(screen.getByRole("tab", { name: "Schedule" })).toBeTruthy();
  });

  it("lists three days of the week at once in the three day schedule", () => {
    renderWithProviders(
      calendar({ viewMode: TimePlanViewMode.SCHEDULE_3_DAYS }),
    );

    // Wednesday to Friday, from today.
    expect(screen.getByText(/Dentist/u)).toBeTruthy();
    expect(screen.getByText(/Standup/u)).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Wed 17 Jun" })).toBeNull();
  });
});
