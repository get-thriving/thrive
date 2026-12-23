// @vitest-environment node
import { afterEach, describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { locationOf } from "@jupiter/core/testing/route-cases";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";

import { loader } from "~/routes/app/workspace/calendar";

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
      await loader(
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

    const result = await loader(loaderArgs(`${PATH}?timePlanRefId=tp`));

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
    const result = await loader(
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
      loader(
        loaderArgs(`${PATH}?date=2026-06-15&period=fortnightly&view=calendar`),
      ),
    ).rejects.toMatchObject({ status: 400 });
  });
});
