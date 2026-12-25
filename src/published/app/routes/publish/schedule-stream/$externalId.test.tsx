import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import {
  aFullDaysEventEntry,
  anInDayEventEntry,
  calendarEntriesOf,
} from "@jupiter/core/apps/calendar/testing/calendar";
import { aStream } from "@jupiter/core/apps/schedule/testing/schedule";
import { NamedEntityTag, RecurringTaskPeriod } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";

import * as page from "~/routes/publish/schedule-stream/$externalId";
import {
  itIsAPublishedPage,
  renderPublishedPage,
} from "~/testing/published-page";

const { loader } = page;

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const IPHONE = "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X)";
const FULL = "?date=2026-06-15&period=weekly&view=schedule";

function load(query: string, userAgent?: string) {
  const args = loaderArgs(`/publish/schedule-stream/ext${query}`, {
    externalId: "ext",
  });
  if (userAgent) {
    args.request.headers.set("User-Agent", userAgent);
  }
  return loader(args);
}

async function locationFor(query: string, userAgent?: string) {
  const response = (await load(query, userAgent)) as Response;
  return response.headers.get("Location");
}

describe("the published schedule stream", () => {
  beforeEach(() => {
    vi.useFakeTimers({ toFake: ["Date"] });
    vi.setSystemTime(new Date("2026-06-15T12:00:00Z"));
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("opens on this week's calendar on a computer", async () => {
    expect(await locationFor("")).toBe(
      "/schedule-stream/ext?date=2026-06-15&period=weekly&view=calendar",
    );
  });

  it("opens on today's calendar on a phone", async () => {
    expect(await locationFor("", IPHONE)).toBe(
      "/schedule-stream/ext?date=2026-06-15&period=daily&view=calendar",
    );
  });

  it("keeps what it was asked for and fills in the rest", async () => {
    expect(await locationFor("?date=2026-01-05&view=schedule")).toBe(
      "/schedule-stream/ext?date=2026-01-05&view=schedule&period=weekly",
    );
  });

  it("shows no period but a day or a week", async () => {
    expect(
      await locationFor("?date=2026-01-05&period=monthly&view=calendar"),
    ).toBe("/schedule-stream/ext?date=2026-01-05&period=weekly&view=calendar");
  });

  it("loads the stream and its calendar for the period asked for", async () => {
    apiClient.schedule.scheduleStreamLoadPublic.mockResolvedValue({
      schedule_stream: {
        name: "Family",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
    } as never);
    apiClient.calendar.calendarLoadPublicForScheduleStream.mockResolvedValue({
      period_start_date: "2026-06-15",
      period_end_date: "2026-06-21",
      prev_period_start_date: "2026-06-08",
      next_period_start_date: "2026-06-22",
      entries: { k: "entries" },
      stats: null,
    } as never);

    const result = await load(FULL);

    expect(apiClient.schedule.scheduleStreamLoadPublic).toHaveBeenCalledWith({
      external_id: "ext",
    });
    expect(
      apiClient.calendar.calendarLoadPublicForScheduleStream,
    ).toHaveBeenCalledWith({
      external_id: "ext",
      right_now: "2026-06-15",
      period: "weekly",
      stats_subperiod: null,
    });
    expect(result).toMatchObject({
      externalId: "ext",
      date: "2026-06-15",
      period: "weekly",
      view: "schedule",
      periodStartDate: "2026-06-15",
      periodEndDate: "2026-06-21",
      prevPeriodStartDate: "2026-06-08",
      nextPeriodStartDate: "2026-06-22",
      entries: { k: "entries" },
      stats: undefined,
    });
    expect((result as { pageMeta: object }).pageMeta).toMatchObject({
      name: "Family",
      ogType: "website",
    });
  });

  it("is not found when nothing is shared there", async () => {
    apiClient.schedule.scheduleStreamLoadPublic.mockRejectedValue(
      makeApiError(404),
    );
    apiClient.calendar.calendarLoadPublicForScheduleStream.mockRejectedValue(
      makeApiError(404),
    );

    await expect(load(FULL)).rejects.toMatchObject({ status: 404 });
  });
});

describe("the published schedule stream, shown", () => {
  const SHOWN = {
    path: `/publish/ext${FULL}`,
    pattern: "/publish/:externalId",
    entityType: NamedEntityTag.SCHEDULE_STREAM,
    loaderData: {
      externalId: "ext",
      scheduleStream: aStream("1", "Work"),
      date: "2026-06-15",
      period: RecurringTaskPeriod.WEEKLY,
      view: "schedule",
      periodStartDate: "2026-06-15",
      periodEndDate: "2026-06-21",
      prevPeriodStartDate: "2026-06-08",
      nextPeriodStartDate: "2026-06-22",
      entries: calendarEntriesOf(
        [anInDayEventEntry("5", "Dentist", "2026-06-15", "08:00", 30)],
        [aFullDaysEventEntry("7", "Conference", "2026-06-17", 1)],
      ),
      stats: undefined,
    },
    shows: "Dentist",
    notFound: "Could not find published schedule stream ext!",
    error:
      "There was an error loading published schedule stream ext! Please try again!",
  };

  itIsAPublishedPage(page, SHOWN);

  it("goes to the week before or after, keeping the rest of what was asked", async () => {
    renderPublishedPage(page, SHOWN);

    const prev = await screen.findByRole("link", { name: /Prev/u });
    expect(prev.getAttribute("href")).toBe(
      "/schedule-stream/ext?date=2026-06-08&period=weekly&view=schedule",
    );
    expect(
      screen.getByRole("link", { name: /Next/u }).getAttribute("href"),
    ).toBe("/schedule-stream/ext?date=2026-06-22&period=weekly&view=schedule");
  });

  it.each([
    [RecurringTaskPeriod.DAILY, "2026-06-15"],
    [RecurringTaskPeriod.WEEKLY, "2026-06-21"],
  ])("shows the %s calendar", async (period, periodEndDate) => {
    renderPublishedPage(page, {
      ...SHOWN,
      loaderData: {
        ...SHOWN.loaderData,
        view: "calendar",
        period,
        periodEndDate,
      },
    });

    expect((await screen.findAllByText(/Dentist/u)).length).toBeGreaterThan(0);
  });
});
