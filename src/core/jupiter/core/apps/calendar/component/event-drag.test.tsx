import type {
  ADate,
  EntityId,
  EntityLink,
  ScheduleInDayEventEntry,
  Timezone,
} from "@jupiter/webapi-client";
import { ScheduleStreamSource } from "@jupiter/webapi-client";
import { act, fireEvent, screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { SnackbarProvider } from "notistack";
import type { PropsWithChildren } from "react";
import { useRef } from "react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

import type {
  CalendarPlaceHandler,
  CalendarRescheduleHandler,
} from "#/core/apps/calendar/component/event-drag";
import {
  CALENDAR_RESCHEDULE_ACTION,
  CalendarEventDragProvider,
  CalendarEventResizeHandle,
  calendarEventDragTargetForEntry,
  calendarEventResizeTargetForEntry,
  calendarEventSelectionKey,
  CalendarPlaceGhost,
  useCalendarDayColumn,
  useCalendarEventDrag,
  useCalendarEventDragActive,
  useCalendarEventSelection,
  useCalendarPendingReschedule,
  useCalendarPlaceActivity,
} from "#/core/apps/calendar/component/event-drag";
import { anInDayEventEntry } from "#/core/apps/calendar/testing/calendar";
import type { CombinedTimeEventInDayEntry } from "#/core/common/sub/time_events/time-event";
import { anInDayBlock } from "#/core/common/sub/time_events/testing/in-day-entry";
import { renderWithProviders } from "#/core/testing/render";

// The grid gives a rem, 16px here, to every quarter hour; each day is a
// column 100px wide, Monday from 0.
const QUARTER_PX = 16;
const DAYS = ["2026-06-15", "2026-06-16", "2026-06-17"] as ADate[];

function combined(entry: ScheduleInDayEventEntry): CombinedTimeEventInDayEntry {
  return { time_event_in_tz: entry.time_event, entry };
}

// Dentist, on Monday 15 June, 10:00 for an hour.
const DENTIST = combined(
  anInDayEventEntry("5", "Dentist", "2026-06-15", "10:00", 60),
);

function Day(props: PropsWithChildren<{ date: ADate }>) {
  const ref = useRef<HTMLDivElement>(null);
  useCalendarDayColumn(props.date, ref);
  return (
    <div ref={ref} data-testid={`day-${props.date}`}>
      <CalendarPlaceGhost date={props.date} deltaHour={0} />
      {props.children}
    </div>
  );
}

function Event(props: {
  entry: CombinedTimeEventInDayEntry;
  onOpen?: () => void;
}) {
  const drag = useCalendarEventDrag(props.entry);
  const selection = useCalendarEventSelection();
  const pending = useCalendarPendingReschedule()([props.entry])[0];
  return (
    <div>
      <button
        type="button"
        data-testid="event"
        {...drag.handleProps}
        onClick={() => {
          selection.selectBlock(calendarEventSelectionKey(props.entry));
          props.onOpen?.();
        }}
      >
        {drag.isDragging ? "dragging" : "still"} at{" "}
        {pending.time_event_in_tz.start_date}{" "}
        {pending.time_event_in_tz.start_time_in_day} for{" "}
        {pending.time_event_in_tz.duration_mins}
      </button>
      <div data-testid="resize">
        <CalendarEventResizeHandle
          entry={props.entry}
          layout={{ offset: 0, columns: 1 }}
          overlapStyle="cascade"
          startOfDay={DateTime.fromISO(
            `${props.entry.time_event_in_tz.start_date}T00:00:00`,
            { zone: "UTC" },
          )}
          deltaHour={0}
        />
      </div>
    </div>
  );
}

function Activity() {
  const drag = useCalendarPlaceActivity({
    activityRefId: "31" as EntityId,
    timePlanRefId: "9" as EntityId,
    archived: false,
    durationMins: 45,
    extraPlacements: [{ activityRefId: "32" as EntityId, durationMins: 15 }],
  });
  return (
    <div data-testid="activity" {...drag.handleProps}>
      Write the report
    </div>
  );
}

function Active() {
  return <span>{useCalendarEventDragActive() ? "active" : "quiet"}</span>;
}

function show(
  entry: CombinedTimeEventInDayEntry = DENTIST,
  handlers: {
    onReschedule?: CalendarRescheduleHandler;
    onPlace?: CalendarPlaceHandler;
    onOpen?: () => void;
  } = {},
  routes: Parameters<typeof renderWithProviders>[1] = {},
) {
  const result = renderWithProviders(
    <SnackbarProvider>
      <CalendarEventDragProvider
        timezone={"UTC" as Timezone}
        onReschedule={handlers.onReschedule}
        onPlace={handlers.onPlace}
      >
        <Active />
        <Activity />
        {DAYS.map((date) => (
          <Day key={date} date={date}>
            {date === entry.time_event_in_tz.start_date && (
              <Event entry={entry} onOpen={handlers.onOpen} />
            )}
          </Day>
        ))}
      </CalendarEventDragProvider>
    </SnackbarProvider>,
    routes,
  );
  DAYS.forEach((date, i) => {
    screen.getByTestId(`day-${date}`).getBoundingClientRect = () =>
      ({
        left: i * 100,
        right: (i + 1) * 100,
        top: 0,
        bottom: 96 * QUARTER_PX,
        width: 100,
        height: 96 * QUARTER_PX,
      }) as DOMRect;
  });
  return result;
}

function press(element: HTMLElement, x: number, y: number) {
  fireEvent.pointerDown(element, {
    pointerId: 1,
    pointerType: "mouse",
    button: 0,
    clientX: x,
    clientY: y,
  });
}

function moveTo(x: number, y: number) {
  fireEvent.pointerMove(window, { pointerId: 1, clientX: x, clientY: y });
}

function release(x: number, y: number) {
  fireEvent.pointerUp(window, { pointerId: 1, clientX: x, clientY: y });
}

function hold() {
  act(() => vi.advanceTimersByTime(400));
}

// Dentist sits at 10:00, 40 quarter hours down.
const AT_DENTIST = { x: 50, y: 40 * QUARTER_PX };

describe("calendarEventDragTargetForEntry", () => {
  it("moves a schedule event of the user's own, by the whole of its block", () => {
    expect(calendarEventDragTargetForEntry(DENTIST)).toEqual({
      kind: "schedule-event-in-day",
      refId: "5",
      blockRefId: "50",
      startDate: "2026-06-15",
      startTimeInDay: "10:00",
      durationMins: 60,
    });
  });

  it("moves a block of a task by itself", () => {
    const block = anInDayBlock({ owner: "TodoTask:std:3" as EntityLink });
    expect(
      calendarEventDragTargetForEntry({
        time_event_in_tz: block,
        entry: {} as never,
      }),
    ).toMatchObject({ kind: "time-event-in-day-block", refId: "21" });
  });

  it("does not move an event from an outside calendar, or what spilled past midnight", () => {
    const outside = combined({
      ...(DENTIST.entry as ScheduleInDayEventEntry),
      event: {
        ...(DENTIST.entry as ScheduleInDayEventEntry).event,
        source: ScheduleStreamSource.EXTERNAL_ICAL,
      },
    });
    expect(calendarEventDragTargetForEntry(outside)).toBeUndefined();
    expect(
      calendarEventDragTargetForEntry({
        ...DENTIST,
        split_from: {
          whole_time_event_in_tz: DENTIST.time_event_in_tz,
          is_continuation: true,
        },
      } as CombinedTimeEventInDayEntry),
    ).toBeUndefined();
  });

  it("resizes only the piece of an event that ends it", () => {
    const whole = {
      ...DENTIST.time_event_in_tz,
      start_time_in_day: "23:00",
      duration_mins: 120,
    } as CombinedTimeEventInDayEntry["time_event_in_tz"];
    const beforeMidnight = {
      ...DENTIST,
      time_event_in_tz: { ...whole, duration_mins: 60 },
      split_from: { whole_time_event_in_tz: whole, is_continuation: false },
    } as CombinedTimeEventInDayEntry;
    const afterMidnight = {
      ...DENTIST,
      time_event_in_tz: {
        ...whole,
        start_date: "2026-06-16",
        start_time_in_day: "00:00",
        duration_mins: 60,
      },
      split_from: { whole_time_event_in_tz: whole, is_continuation: true },
    } as CombinedTimeEventInDayEntry;

    expect(calendarEventResizeTargetForEntry(beforeMidnight)).toBeUndefined();
    expect(calendarEventResizeTargetForEntry(afterMidnight)).toMatchObject({
      blockRefId: "50",
      startTimeInDay: "23:00",
      durationMins: 120,
    });
  });
});

describe("CalendarEventDragProvider", () => {
  beforeEach(() => {
    vi.useFakeTimers({
      toFake: [
        "setTimeout",
        "clearTimeout",
        "requestAnimationFrame",
        "cancelAnimationFrame",
      ],
    });
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("moves a held event to the day and quarter hour it is dropped on", () => {
    const onReschedule = vi.fn();
    const onOpen = vi.fn();
    show(DENTIST, { onReschedule, onOpen });
    const event = screen.getByTestId("event");

    press(event, AT_DENTIST.x, AT_DENTIST.y);
    hold();
    expect(screen.getByText("active")).toBeTruthy();
    moveTo(150, AT_DENTIST.y + 2 * QUARTER_PX);
    expect(event.textContent).toContain("dragging");
    expect(screen.getByText("Tue 16 Jun [10:30 - 11:30]")).toBeTruthy();
    release(150, AT_DENTIST.y + 2 * QUARTER_PX);

    expect(onReschedule).toHaveBeenCalledWith({
      kind: "schedule-event-in-day",
      refId: "5",
      blockRefId: "50",
      startDate: "2026-06-16",
      startTimeInDay: "10:30",
      userTimezone: "UTC",
    });
    expect(screen.getByText("quiet")).toBeTruthy();
    // Letting go does not also open the event.
    fireEvent.click(event);
    expect(onOpen).not.toHaveBeenCalled();
    fireEvent.click(event);
    expect(onOpen).toHaveBeenCalledTimes(1);
  });

  it("keeps an event in its day, from midnight to the last quarter hour", () => {
    const onReschedule = vi.fn();
    show(DENTIST, { onReschedule });

    press(screen.getByTestId("event"), AT_DENTIST.x, AT_DENTIST.y);
    hold();
    moveTo(AT_DENTIST.x, AT_DENTIST.y - 100 * QUARTER_PX);
    release(AT_DENTIST.x, AT_DENTIST.y - 100 * QUARTER_PX);
    press(screen.getByTestId("event"), AT_DENTIST.x, AT_DENTIST.y);
    hold();
    moveTo(AT_DENTIST.x, AT_DENTIST.y + 100 * QUARTER_PX);
    release(AT_DENTIST.x, AT_DENTIST.y + 100 * QUARTER_PX);

    expect(onReschedule.mock.calls.map(([f]) => f.startTimeInDay)).toEqual([
      "00:00",
      "23:45",
    ]);
  });

  it("leaves an event be when it was not held long enough, or the press became a scroll", () => {
    const onReschedule = vi.fn();
    const onOpen = vi.fn();
    show(DENTIST, { onReschedule, onOpen });
    const event = screen.getByTestId("event");

    press(event, AT_DENTIST.x, AT_DENTIST.y);
    act(() => vi.advanceTimersByTime(200));
    release(AT_DENTIST.x, AT_DENTIST.y);
    fireEvent.click(event);
    expect(onOpen).toHaveBeenCalledTimes(1);

    press(event, AT_DENTIST.x, AT_DENTIST.y);
    moveTo(AT_DENTIST.x, AT_DENTIST.y + 20);
    hold();
    moveTo(150, AT_DENTIST.y + 60);
    release(150, AT_DENTIST.y + 60);

    expect(onReschedule).not.toHaveBeenCalled();
    expect(event.textContent).toContain("still");
  });

  it("drops nothing when let go where it was, or on Escape", () => {
    const onReschedule = vi.fn();
    show(DENTIST, { onReschedule });

    press(screen.getByTestId("event"), AT_DENTIST.x, AT_DENTIST.y);
    hold();
    release(AT_DENTIST.x, AT_DENTIST.y + 3);
    press(screen.getByTestId("event"), AT_DENTIST.x, AT_DENTIST.y);
    hold();
    moveTo(150, AT_DENTIST.y);
    fireEvent.keyDown(window, { key: "Escape" });
    release(150, AT_DENTIST.y);

    expect(onReschedule).not.toHaveBeenCalled();
  });

  it("does not let an event of an outside calendar be held", () => {
    const outside = combined({
      ...(DENTIST.entry as ScheduleInDayEventEntry),
      event: {
        ...(DENTIST.entry as ScheduleInDayEventEntry).event,
        source: ScheduleStreamSource.EXTERNAL_ICAL,
      },
    });
    const onReschedule = vi.fn();
    show(outside, { onReschedule });

    press(screen.getByTestId("event"), AT_DENTIST.x, AT_DENTIST.y);
    hold();
    moveTo(150, AT_DENTIST.y);
    release(150, AT_DENTIST.y);

    expect(screen.getByText("quiet")).toBeTruthy();
    expect(onReschedule).not.toHaveBeenCalled();
  });

  it("stretches a picked event by its grabber, at once", () => {
    const onReschedule = vi.fn();
    show(DENTIST, { onReschedule });
    expect(screen.getByTestId("resize").childElementCount).toBe(0);
    fireEvent.click(screen.getByTestId("event"));
    const grabber = screen.getByTestId("resize")
      .firstElementChild as HTMLElement;

    press(grabber, AT_DENTIST.x, 44 * QUARTER_PX);
    moveTo(AT_DENTIST.x, 46 * QUARTER_PX);
    expect(screen.getByText("Mon 15 Jun [10:00 - 11:30]")).toBeTruthy();
    release(AT_DENTIST.x, 46 * QUARTER_PX);

    expect(onReschedule).toHaveBeenCalledWith({
      kind: "schedule-event-in-day",
      refId: "5",
      blockRefId: "50",
      startDate: "2026-06-15",
      startTimeInDay: "10:00",
      durationMins: "90",
      userTimezone: "UTC",
    });
  });

  it("does not shrink an event below a quarter hour", () => {
    const onReschedule = vi.fn();
    show(DENTIST, { onReschedule });
    fireEvent.click(screen.getByTestId("event"));
    const grabber = screen.getByTestId("resize")
      .firstElementChild as HTMLElement;

    press(grabber, AT_DENTIST.x, 44 * QUARTER_PX);
    moveTo(AT_DENTIST.x, 0);
    release(AT_DENTIST.x, 0);

    expect(onReschedule.mock.calls[0][0].durationMins).toBe("15");
  });

  it("places an activity where it is dropped on the calendar", () => {
    const onPlace = vi.fn();
    show(DENTIST, { onPlace });
    const activity = screen.getByTestId("activity");

    press(activity, 500, 2000);
    hold();
    expect(screen.getByText("Drop on the calendar")).toBeTruthy();
    moveTo(250, 36 * QUARTER_PX);
    expect(screen.getByText("Wed 17 Jun [09:00 - 09:45]")).toBeTruthy();
    expect(screen.getByTestId("day-2026-06-17").childElementCount).toBe(1);
    release(250, 36 * QUARTER_PX);

    expect(onPlace).toHaveBeenCalledWith({
      timePlanActivityRefId: "31",
      startDate: "2026-06-17",
      startTimeInDay: "09:00",
      durationMins: "45",
      extraPlacements: JSON.stringify([
        { activityRefId: "32", durationMins: 15 },
      ]),
      userTimezone: "UTC",
    });
  });

  it("places nothing when an activity is let go off the calendar", () => {
    const onPlace = vi.fn();
    show(DENTIST, { onPlace });

    press(screen.getByTestId("activity"), 500, 2000);
    hold();
    moveTo(500, 100);
    release(500, 100);

    expect(onPlace).not.toHaveBeenCalled();
  });
});

describe("CalendarEventDragProvider, saving a move itself", () => {
  beforeEach(() => {
    vi.useFakeTimers({
      toFake: [
        "setTimeout",
        "clearTimeout",
        "requestAnimationFrame",
        "cancelAnimationFrame",
      ],
    });
  });

  afterEach(() => {
    vi.useRealTimers();
  });

  it("shows the event where it was dropped while the move is saved, and says when it could not be", async () => {
    let answer: (value: unknown) => void = () => undefined;
    show(
      DENTIST,
      {},
      {
        path: "/app/workspace/calendar",
        routes: [
          {
            path: CALENDAR_RESCHEDULE_ACTION,
            action: () =>
              new Promise((resolve) => {
                answer = resolve;
              }),
          },
        ],
      },
    );
    const event = screen.getByTestId("event");

    press(event, AT_DENTIST.x, AT_DENTIST.y);
    hold();
    moveTo(AT_DENTIST.x, AT_DENTIST.y + 4 * QUARTER_PX);
    release(AT_DENTIST.x, AT_DENTIST.y + 4 * QUARTER_PX);
    vi.useRealTimers();

    expect(
      await screen.findByText("still at 2026-06-15 11:00 for 60"),
    ).toBeTruthy();
    await act(async () =>
      answer({
        theType: "some-error-no-data",
        globalError: null,
        fieldErrors: {},
      }),
    );

    expect(
      await screen.findByText("Could not save that! Please try again!"),
    ).toBeTruthy();
    expect(
      await screen.findByText("still at 2026-06-15 10:00 for 60"),
    ).toBeTruthy();
  });
});

describe("without a provider", () => {
  it("leaves events where they are", () => {
    function Bare() {
      const drag = useCalendarEventDrag(DENTIST);
      return <span>{Object.keys(drag.handleProps).length} handlers</span>;
    }
    renderWithProviders(<Bare />);

    expect(screen.getByText("0 handlers")).toBeTruthy();
  });
});
