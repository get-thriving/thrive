import { act, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute, routeState } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  untilSettled,
} from "@jupiter/core/testing/route-page";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { calendarEntriesOf } from "@jupiter/core/apps/calendar/testing/calendar";
import { View } from "@jupiter/core/apps/calendar/component/shared";

import * as page from "~/routes/app/workspace/calendar";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/calendar";

function withUserAgent(path: string, userAgent: string) {
  const args = loaderArgs(path);
  args.request.headers.set("User-Agent", userAgent);
  return args;
}

describe("the calendar's loader", () => {
  afterEach(() => {
    vi.useRealTimers();
  });

  it("loads the period of the day asked for", async () => {
    apiClient.calendar.calendarLoadForDateAndPeriod.mockResolvedValue({
      period_start_date: "2026-06-15",
      period_end_date: "2026-06-21",
      prev_period_start_date: "2026-06-08",
      next_period_start_date: "2026-06-22",
      entries: { schedule_event_in_day_entries: [] },
      stats: null,
      additional_timezones: ["UTC"],
    } as never);

    expect(
      await page.loader(
        loaderArgs(
          `${PATH}?date=2026-06-17&period=${RecurringTaskPeriod.WEEKLY}&view=calendar`,
        ),
      ),
    ).toEqual({
      date: "2026-06-17",
      period: RecurringTaskPeriod.WEEKLY,
      view: "calendar",
      periodStartDate: "2026-06-15",
      periodEndDate: "2026-06-21",
      prevPeriodStartDate: "2026-06-08",
      nextPeriodStartDate: "2026-06-22",
      entries: { schedule_event_in_day_entries: [] },
      stats: undefined,
      additionalTimezones: ["UTC"],
    });
    expect(
      apiClient.calendar.calendarLoadForDateAndPeriod,
    ).toHaveBeenCalledWith(
      expect.objectContaining({
        right_now: "2026-06-17",
        period: RecurringTaskPeriod.WEEKLY,
      }),
    );
  });

  it("fills in today, a week and the calendar view, keeping the rest", async () => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date(2026, 5, 15, 12));

    const result = await page.loader(loaderArgs(`${PATH}?timePlanRefId=tp`));

    const to = new URL(locationOf(result) ?? "", "http://x");
    expect(to.pathname).toBe(PATH);
    expect(Object.fromEntries(to.searchParams)).toEqual({
      timePlanRefId: "tp",
      date: "2026-06-15",
      period: RecurringTaskPeriod.WEEKLY,
      view: "calendar",
    });
    expect(
      apiClient.calendar.calendarLoadForDateAndPeriod,
    ).not.toHaveBeenCalled();
  });

  it("shows a phone a day at a time", async () => {
    const result = await page.loader(
      withUserAgent(
        `${PATH}?date=2026-06-15`,
        "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 Thrive/1.0 Capacitor",
      ),
    );

    expect(
      new URL(locationOf(result) ?? "", "http://x").searchParams.get("period"),
    ).toBe(RecurringTaskPeriod.DAILY);
  });

  it("refuses a period it does not know", async () => {
    await expect(
      page.loader(
        loaderArgs(`${PATH}?date=2026-06-15&period=fortnightly&view=calendar`),
      ),
    ).rejects.toMatchObject({ status: 400 });
  });
});

describe("the calendar, shown", () => {
  const WEEK = {
    periodStartDate: "2026-06-15",
    periodEndDate: "2026-06-21",
    prevPeriodStartDate: "2026-06-08",
    nextPeriodStartDate: "2026-06-22",
  };

  function show(
    period: RecurringTaskPeriod,
    view: View,
    dates: Record<string, string> = WEEK,
  ) {
    return renderRoute(page, {
      path: `${PATH}?date=2026-06-15&period=${period}&view=${view}`,
      pattern: PATH,
      loaderData: {
        date: "2026-06-15",
        period,
        view,
        ...dates,
        entries: calendarEntriesOf(),
        stats: { subperiod: RecurringTaskPeriod.DAILY, per_subperiod: [] },
        additionalTimezones: [],
      },
    });
  }

  it("steps a period back or on, or to today, keeping the view", async () => {
    show(RecurringTaskPeriod.WEEKLY, View.CALENDAR);

    const link = async (name: string) =>
      (await screen.findAllByRole("link", { name }))[0].getAttribute("href");
    expect(await link("Prev")).toBe(
      `${PATH}?date=2026-06-08&period=weekly&view=calendar`,
    );
    expect(await link("Next")).toBe(
      `${PATH}?date=2026-06-22&period=weekly&view=calendar`,
    );
    expect(await link("Today")).toMatch(
      /^\/app\/workspace\/calendar\?date=\d{4}-\d{2}-\d{2}&period=weekly/u,
    );
  });

  it.each([
    [RecurringTaskPeriod.MONTHLY, View.CALENDAR, "Viewing Jun 2026"],
    [RecurringTaskPeriod.QUARTERLY, View.CALENDAR, "Viewing Q2 2026"],
    [RecurringTaskPeriod.YEARLY, View.CALENDAR, "Viewing 2026"],
    [RecurringTaskPeriod.MONTHLY, View.SCHEDULE, "Viewing June 2026"],
  ])("draws a %s %s", async (period, view, heading) => {
    show(period, view, {
      ...WEEK,
      periodStartDate: "2026-06-01",
      periodEndDate: "2026-06-30",
    });

    expect(await screen.findByText(heading)).toBeTruthy();
  });

  it.each([
    [RecurringTaskPeriod.DAILY, View.CALENDAR],
    [RecurringTaskPeriod.WEEKLY, View.CALENDAR],
  ])("draws a %s %s", async (period, view) => {
    show(period, view);

    expect(await screen.findAllByText("Jun")).not.toHaveLength(0);
  });

  it.each([
    [RecurringTaskPeriod.DAILY, "2026-06-15", "Viewing 15 Jun 2026"],
    [
      RecurringTaskPeriod.WEEKLY,
      "2026-06-21",
      "Viewing W25 2026 from 15 Jun to 21 Jun",
    ],
  ])("lists a %s schedule", async (period, periodEndDate, heading) => {
    show(period, View.SCHEDULE, { ...WEEK, periodEndDate });

    expect(await screen.findByText(heading)).toBeTruthy();
  });

  it.each([
    ["Period", "Monthly", "period=monthly"],
    ["View", "Schedule", "view=schedule"],
  ])("goes to another %s", async (filter, option, search) => {
    const { user } = show(RecurringTaskPeriod.WEEKLY, View.CALENDAR);

    await user.click(await screen.findByRole("combobox", { name: filter }));
    await user.click(screen.getByRole("option", { name: option }));

    await untilSettled(search);
    expect(routeState().search).toContain(search);
  });

  it("keeps up with the time of day", async () => {
    vi.useFakeTimers({ toFake: ["setInterval", "clearInterval"] });
    show(RecurringTaskPeriod.DAILY, View.CALENDAR);

    expect(await screen.findAllByText("Jun")).not.toHaveLength(0);
    act(() => {
      vi.advanceTimersByTime(5 * 60 * 1000);
    });
    expect(screen.getAllByText("Jun")).not.toHaveLength(0);
  });

  itExplainsLoadErrors(page, {
    path: `${PATH}?date=2026-06-15&period=weekly&view=calendar`,
    pattern: PATH,
    error: "There was an error loading the calendar events! Please try again!",
  });
});
