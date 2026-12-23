import type { EntityId } from "@jupiter/webapi-client";
import { RecurringTaskPeriod } from "@jupiter/webapi-client";
import { render, screen } from "@testing-library/react";
import { createRoutesStub } from "react-router";
import { describe, expect, it } from "vitest";

import {
  calendarEventLinkKey,
  CalendarEventLink,
  calendarEventWorkspacePath,
  calendarEventWorkspacePathFromTimePlan,
  calendarLeafReturnLocation,
  CalendarNavigationProvider,
  isCreatingCalendarInDayEvent,
  parseOpenCalendarInDayEvent,
  publishedScheduleStreamCalendarNavigation,
  TIME_PLAN_ACTIVITY_TIME_EVENT_PARAM,
  timePlanCalendarNavigation,
  useCalendarStatsPath,
  useCreatingCalendarInDayEvent,
  useOpenCalendarInDayEvent,
} from "#/core/apps/calendar/component/calendar-navigation";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { Providers, renderWithProviders } from "#/core/testing/render";

const NONE = new URLSearchParams();

describe("calendar event paths", () => {
  it("names an event by its kind and id", () => {
    expect(calendarEventLinkKey("time-event-in-day-block", "4")).toBe(
      "time-event-in-day-block:4",
    );
  });

  it.each([
    [
      "schedule-event-in-day",
      "/app/workspace/calendar/schedule/event-in-day/4",
    ],
    [
      "schedule-event-full-days",
      "/app/workspace/calendar/schedule/event-full-days/4",
    ],
    [
      "time-event-in-day-block",
      "/app/workspace/calendar/time-event/in-day-block/4",
    ],
    [
      "time-event-full-days-block",
      "/app/workspace/calendar/time-event/full-days-block/4",
    ],
  ] as const)("opens a %s in the calendar", (kind, path) => {
    expect(calendarEventWorkspacePath(kind, "4")).toBe(path);
    expect(calendarEventWorkspacePathFromTimePlan(kind, "4", "9")).toBe(
      `${path}?timePlanRefId=9`,
    );
  });

  it("opens an event of a time plan at its activity, or else in the plan", () => {
    const navigation = timePlanCalendarNavigation(
      "9" as EntityId,
      new Map([
        [calendarEventLinkKey("time-event-in-day-block", "4"), "21"],
        [calendarEventLinkKey("schedule-event-in-day", "5"), "22"],
      ]),
    );

    expect(navigation.eventPath("time-event-in-day-block", "4")).toBe(
      `/app/workspace/apps/time-plans/9/21?${TIME_PLAN_ACTIVITY_TIME_EVENT_PARAM}=4`,
    );
    expect(navigation.eventPath("schedule-event-in-day", "5")).toBe(
      "/app/workspace/apps/time-plans/9/22",
    );
    expect(navigation.eventPath("schedule-event-full-days", "6")).toBe(
      "/app/workspace/apps/time-plans/9/calendar-event/schedule-event-full-days/6",
    );
    expect(navigation.newInDayEventPath(new URLSearchParams("date=x"))).toBe(
      "/app/workspace/apps/time-plans/9/new-schedule-event-in-day?date=x",
    );
    expect(
      navigation.statsPath(
        "/stats",
        "2026-06-15",
        RecurringTaskPeriod.WEEKLY,
        "calendar",
      ),
    ).toBe(
      "/app/workspace/calendar/stats?date=2026-06-15&period=weekly&view=calendar",
    );
  });

  it("opens only the schedule events of a published stream", () => {
    const navigation = publishedScheduleStreamCalendarNavigation("abc");

    expect(navigation.eventPath("schedule-event-in-day", "4")).toBe(
      "/schedule-stream/abc/in-day-event/4",
    );
    expect(navigation.eventPath("schedule-event-full-days", "4")).toBe(
      "/schedule-stream/abc/full-days-event/4",
    );
    expect(
      navigation.eventPath("time-event-in-day-block", "4"),
    ).toBeUndefined();
    expect(navigation.newInDayEventPath(NONE)).toBeUndefined();
  });
});

describe("calendarLeafReturnLocation", () => {
  it("goes back to the calendar, without where an event was dragged from", () => {
    expect(
      calendarLeafReturnLocation(
        new URLSearchParams(
          "date=2026-06-15&period=weekly&sourceStartDate=x&sourceStartTimeInDay=y&sourceDurationMins=z",
        ),
      ),
    ).toBe("/app/workspace/calendar?date=2026-06-15&period=weekly");
  });

  it("goes back to the time plan the calendar was opened from", () => {
    expect(
      calendarLeafReturnLocation(new URLSearchParams("timePlanRefId=9")),
    ).toContain("/app/workspace/apps/time-plans/9");
  });
});

describe("parseOpenCalendarInDayEvent", () => {
  it.each([
    [
      "/app/workspace/calendar/schedule/event-in-day/4",
      "",
      "schedule-event-in-day",
      "4",
    ],
    [
      "/app/workspace/calendar/time-event/in-day-block/4",
      "",
      "time-event-in-day-block",
      "4",
    ],
    [
      "/app/workspace/apps/time-plans/9/calendar-event/time-event-in-day-block/4",
      "",
      "time-event-in-day-block",
      "4",
    ],
    ["/schedule-stream/abc/in-day-event/4", "", "schedule-event-in-day", "4"],
    [
      "/publish/schedule-stream/abc/in-day-event/4",
      "",
      "schedule-event-in-day",
      "4",
    ],
    [
      "/app/workspace/apps/time-plans/9/21",
      `${TIME_PLAN_ACTIVITY_TIME_EVENT_PARAM}=4`,
      "time-event-in-day-block",
      "4",
    ],
    ["/app/workspace/apps/time-plans/9/21", "", "time-plan-activity", "21"],
  ])("finds the event open at %s?%s", (pathname, query, kind, refId) => {
    expect(
      parseOpenCalendarInDayEvent(pathname, new URLSearchParams(query)),
    ).toEqual({ kind, refId });
  });

  it.each([
    "/app/workspace/calendar/schedule/event-in-day/new",
    "/app/workspace/calendar/time-event/in-day-block/new-for-habit",
    "/app/workspace/apps/time-plans/9/calendar-event/schedule-event-full-days/4",
    "/app/workspace/apps/time-plans/9/new",
    "/app/workspace/apps/time-plans/9/add-from-current-habits",
    "/app/workspace/calendar",
  ])("finds no in-day event open at %s", (pathname) => {
    expect(parseOpenCalendarInDayEvent(pathname, NONE)).toBeNull();
  });
});

describe("isCreatingCalendarInDayEvent", () => {
  it.each([
    ["/app/workspace/calendar/schedule/event-in-day/new", true],
    ["/app/workspace/calendar/time-event/in-day-block/new-for-habit", true],
    ["/app/workspace/apps/time-plans/9/new-schedule-event-in-day", true],
    ["/app/workspace/calendar/schedule/event-in-day/4", false],
    ["/app/workspace/apps/time-plans/9/21", false],
    ["/app/workspace/calendar", false],
  ])("at %s is %s", (pathname, creating) => {
    expect(isCreatingCalendarInDayEvent(pathname)).toBe(creating);
  });
});

function OpenEvent() {
  const open = useOpenCalendarInDayEvent();
  const creating = useCreatingCalendarInDayEvent();
  return (
    <span>
      {open ? `${open.kind}:${open.refId}` : "none"} {creating ? "new" : "old"}
    </span>
  );
}

function showAt(path: string, displayType: DisplayType | undefined) {
  const Stub = createRoutesStub([
    {
      path: "/app/workspace/calendar/*",
      handle: displayType === undefined ? undefined : { displayType },
      Component: () => (
        <Providers>
          <OpenEvent />
        </Providers>
      ),
    },
  ]);
  return render(<Stub initialEntries={[path]} />);
}

describe("useOpenCalendarInDayEvent", () => {
  it("finds the event a leaf page shows", async () => {
    showAt("/app/workspace/calendar/schedule/event-in-day/4", DisplayType.LEAF);

    expect(await screen.findByText("schedule-event-in-day:4 old")).toBeTruthy();
  });

  it("finds none off a leaf page", async () => {
    showAt("/app/workspace/calendar/schedule/event-in-day/new", undefined);

    expect(await screen.findByText("none new")).toBeTruthy();
  });
});

describe("CalendarEventLink", () => {
  it("links to the event, keeping where the calendar is", async () => {
    renderWithProviders(
      <CalendarEventLink kind="schedule-event-in-day" refId="4">
        Dentist
      </CalendarEventLink>,
      { path: "/app/workspace/calendar" },
    );

    expect(
      (await screen.findByRole("link", { name: "Dentist" })).getAttribute(
        "href",
      ),
    ).toBe("/app/workspace/calendar/schedule/event-in-day/4");
  });

  it("shows the event without a link where it can't be opened", async () => {
    renderWithProviders(
      <CalendarNavigationProvider
        value={publishedScheduleStreamCalendarNavigation("abc")}
      >
        <CalendarEventLink kind="time-event-in-day-block" refId="4">
          Focus time
        </CalendarEventLink>
      </CalendarNavigationProvider>,
    );

    expect(await screen.findByText("Focus time")).toBeTruthy();
    expect(screen.queryByRole("link")).toBeNull();
  });
});

describe("useCalendarStatsPath", () => {
  it("goes to the stats of the calendar it is in", async () => {
    function Stats() {
      return (
        <span>
          {useCalendarStatsPath(
            "/stats",
            "2026-06-15",
            RecurringTaskPeriod.MONTHLY,
            "schedule",
          )}
        </span>
      );
    }
    renderWithProviders(<Stats />);

    expect(
      await screen.findByText(
        "/app/workspace/calendar/stats?date=2026-06-15&period=monthly&view=schedule",
      ),
    ).toBeTruthy();
  });
});
