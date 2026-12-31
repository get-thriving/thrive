import type {
  ADate,
  BigPlanMilestoneEntry,
  EntityLink,
  PersonOccasionEntry,
  ScheduleFullDaysEventEntry,
  Tag,
  Timezone,
  VacationEntry,
} from "@jupiter/webapi-client";
import {
  BigPlanStatus,
  InboxTaskStatus,
  OccasionKind,
  RecurringTaskPeriod,
} from "@jupiter/webapi-client";
import { fireEvent, screen, waitFor } from "@testing-library/react";
import { DateTime } from "luxon";
import type { ReactNode } from "react";
import { useLocation } from "react-router";
import { describe, expect, it } from "vitest";

import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import {
  bigPlanNameForEvent,
  ViewAsScheduleTimeEventFullDaysRows,
  ViewAsScheduleTimeEventInDaysRows,
  calendarTimeColumnsWidthRem,
  choreNameForEvent,
  habitNameForEvent,
  todoTaskNameForEvent,
  View,
  ViewAsCalendarDateHeader,
  ViewAsCalendarLeftColumn,
  ViewAsCalendarTimeEventFullDaysCell,
  ViewAsCalendarTimeEventInDayColumn,
  ViewAsCalendarTimezoneHeaderCell,
  ViewAsStatsPerSubperiod,
} from "#/core/apps/calendar/component/shared";
import {
  aFullDaysEventEntry,
  anInDayEventEntry,
  someCalendarStats,
} from "#/core/apps/calendar/testing/calendar";
import { aChore } from "#/core/apps/chores/testing/chore";
import { aHabit } from "#/core/apps/habits/testing/habit";
import { anActivity } from "#/core/apps/time_plans/testing/activity";
import { aTodoTask } from "#/core/apps/todo/testing/todo-task";
import { anInboxTask } from "#/core/common/sub/inbox_tasks/testing/inbox-task";
import { aFullDaysBlock } from "#/core/common/sub/time_events/testing/full-days-entry";
import { anInDayBlock } from "#/core/common/sub/time_events/testing/in-day-entry";
import type {
  CombinedTimeEventFullDaysEntry,
  CombinedTimeEventInDayEntry,
} from "#/core/common/sub/time_events/time-event";
import { buildStrataTheme } from "#/core/infra/component/strata-theme";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { renderWithProviders, routeState } from "#/core/testing/render";

const UTC = "UTC" as Timezone;

describe("the names of events", () => {
  it("say how far along a big plan or a task is", () => {
    expect(
      [
        BigPlanStatus.NOT_STARTED,
        BigPlanStatus.IN_PROGRESS,
        BigPlanStatus.DONE,
        BigPlanStatus.NOT_DONE,
      ].map((status) =>
        bigPlanNameForEvent(aBigPlan("3", "Move house", { status })),
      ),
    ).toEqual([
      "Move house",
      "🚧 Move house",
      "✅ Move house",
      "❌ Move house",
    ]);
    const todo = aTodoTask("4", { name: "Buy milk" as never });
    expect(
      [
        InboxTaskStatus.NOT_STARTED,
        InboxTaskStatus.IN_PROGRESS,
        InboxTaskStatus.DONE,
        InboxTaskStatus.NOT_DONE,
      ].map((status) =>
        todoTaskNameForEvent(todo, anInboxTask("8", { status })),
      ),
    ).toEqual(["Buy milk", "🚧 Buy milk", "✅ Buy milk", "❌ Buy milk"]);
  });

  it("mark a habit and a chore", () => {
    expect(habitNameForEvent(aHabit("5", "Meditate"))).toBe("🔄 Meditate");
    expect(choreNameForEvent(aChore("6", "Sweep the porch"))).toBe(
      "🧹 Sweep the porch",
    );
  });
});

describe("calendarTimeColumnsWidthRem", () => {
  it("gives a column of hours a timezone", () => {
    expect(calendarTimeColumnsWidthRem()).toBe(3.5);
    expect(
      calendarTimeColumnsWidthRem([
        "Europe/London",
        "Asia/Tokyo",
      ] as Timezone[]),
    ).toBe(10.5);
  });
});

describe("ViewAsCalendarDateHeader", () => {
  it("names the day, and marks today", () => {
    const primary = buildStrataTheme().palette.primary.main;
    renderWithProviders(
      <>
        <ViewAsCalendarDateHeader
          today={"2026-06-15" as ADate}
          date={"2026-06-15" as ADate}
        />
        <ViewAsCalendarDateHeader
          today={"2026-06-15" as ADate}
          date={"2026-06-16" as ADate}
        />
      </>,
    );

    const [today, tomorrow] = ["Mon", "Tue"].map(
      (day) => screen.getByText(day).parentElement!,
    );
    expect(screen.getByText("15")).toBeTruthy();
    expect(getComputedStyle(today).backgroundColor).toBe(primary);
    expect(getComputedStyle(tomorrow).backgroundColor).not.toBe(primary);
  });
});

describe("ViewAsCalendarTimezoneHeaderCell", () => {
  it("names each timezone only when there is more than one", () => {
    const { unmount } = renderWithProviders(
      <ViewAsCalendarTimezoneHeaderCell timezone={UTC} />,
    );
    expect(document.getElementById("calendar-timezone-labels")).toBeNull();
    unmount();

    renderWithProviders(
      <ViewAsCalendarTimezoneHeaderCell
        timezone={"Europe/Bucharest" as Timezone}
        additionalTimezones={["America/New_York"] as Timezone[]}
      />,
    );
    expect(
      document.getElementById("calendar-timezone-labels")!.textContent,
    ).toBe("BucharestNew York");
  });
});

describe("ViewAsCalendarLeftColumn", () => {
  function hoursOf(column: number): string[] {
    return [
      ...document.getElementById(`calendar-hours-column-${column}`)!.children,
    ].map((hour) => hour.textContent ?? "");
  }

  it("labels every hour of the day, in every timezone", () => {
    renderWithProviders(
      <ViewAsCalendarLeftColumn
        rightNow={DateTime.fromISO("2026-06-15T09:30:00Z")}
        timezone={"Europe/London" as Timezone}
        additionalTimezones={["Europe/Bucharest"] as Timezone[]}
        date={"2026-06-15" as ADate}
      />,
    );

    expect(hoursOf(0)).toHaveLength(24);
    expect(hoursOf(1)).toHaveLength(24);
    expect(hoursOf(1)[0]).not.toBe(hoursOf(0)[0]);
    expect(hoursOf(1)[0]).toBe(hoursOf(0)[2]);
  });

  it("can start at the hour it is now", () => {
    renderWithProviders(
      <ViewAsCalendarLeftColumn
        rightNow={DateTime.fromISO("2026-06-15T09:30:00Z")}
        timezone={UTC}
        date={"2026-06-15" as ADate}
        showOnlyFromRightNowIfDaily
      />,
    );

    expect(hoursOf(0)).toHaveLength(15);
  });
});

describe("ViewAsStatsPerSubperiod", () => {
  it("counts the events of a period, linking to them", () => {
    const stats = someCalendarStats(RecurringTaskPeriod.DAILY, "2026-06-15", {
      todo_task_cnt: 4,
    });
    renderWithProviders(
      <>
        <ViewAsStatsPerSubperiod
          view={View.CALENDAR}
          forceColumn={false}
          showCompact={false}
          stats={stats}
          calendarLocation=""
        />
        <ViewAsStatsPerSubperiod
          view={View.SCHEDULE}
          forceColumn
          showCompact
          stats={stats}
          calendarLocation="/stats"
        />
      </>,
    );

    const [full, compact] = screen.getAllByRole("link");
    expect(full.textContent).toContain("📝 4 from todo task");
    expect(compact.textContent).toContain("📝 4");
    expect(compact.textContent).not.toContain("from");
    expect(compact.getAttribute("href")).toBe(
      "/app/workspace/calendar/stats?date=2026-06-15&period=daily&view=schedule",
    );
  });
});

function fullDays(
  owner: string,
  entry: unknown,
  overrides = {},
): CombinedTimeEventFullDaysEntry {
  const block = aFullDaysBlock({ owner: owner as EntityLink, ...overrides });
  return {
    time_event: block,
    entry: {
      time_event: block,
      ...(entry as object),
    } as CombinedTimeEventFullDaysEntry["entry"],
  };
}

describe("ViewAsCalendarTimeEventFullDaysCell", () => {
  it.each([
    [
      "a schedule event, with its tags and place",
      (() => {
        const entry = aFullDaysEventEntry("7", "Conference", "2026-06-15", 2);
        return {
          time_event: entry.time_event,
          entry: {
            ...entry,
            tags: [{ name: "work" } as Tag],
            location: { name: "Berlin" },
          } as ScheduleFullDaysEventEntry,
        };
      })(),
      /Conference #work.*@Berlin/u,
      "/app/workspace/calendar/schedule/event-full-days/7",
    ],
    [
      "a vacation",
      fullDays("Vacation:std:4", {
        vacation: { name: "Summer in Crete" },
      } as VacationEntry),
      /🌴 Summer in Crete/u,
      "/app/workspace/calendar/time-event/full-days-block/11",
    ],
    [
      "a birthday",
      fullDays(
        "Occasion:std:4",
        {
          contact: { ref_id: "2", name: "Grace" },
          occasion: { kind: OccasionKind.BIRTHDAY, name: "Birthday" },
          occasion_time_event: aFullDaysBlock({ ref_id: "12" as never }),
        } as unknown as PersonOccasionEntry,
        { start_date: "2026-06-15" },
      ),
      /^👨 Grace's Birthday/u,
      "/app/workspace/calendar/time-event/full-days-block/12",
    ],
    [
      "a big plan milestone",
      fullDays("BigPlanMilestone:std:4", {
        big_plan_milestone: { name: "Movers booked" },
      } as BigPlanMilestoneEntry),
      /🚩 Movers booked/u,
      "/app/workspace/calendar/time-event/full-days-block/11",
    ],
  ])("shows %s, linking to it", (_, entry, name, href) => {
    renderWithProviders(
      <ViewAsCalendarTimeEventFullDaysCell entry={entry} isAdding={false} />,
    );

    expect(screen.getByRole("link", { name }).getAttribute("href")).toBe(href);
  });

  it("does not link anywhere while an event is being added", () => {
    renderWithProviders(
      <ViewAsCalendarTimeEventFullDaysCell
        entry={fullDays("Vacation:std:4", {
          vacation: { name: "Summer in Crete" },
        })}
        isAdding
      />,
    );

    expect(screen.getByText(/Summer in Crete/u)).toBeTruthy();
    expect(screen.queryByRole("link")).toBeNull();
  });
});

function inDay(
  refId: string,
  owner: string,
  startTime: string,
  entry: unknown,
): CombinedTimeEventInDayEntry {
  return {
    time_event_in_tz: anInDayBlock({
      ref_id: refId as never,
      owner: owner as EntityLink,
      start_time_in_day: startTime as never,
      duration_mins: 60,
    }),
    entry: entry as CombinedTimeEventInDayEntry["entry"],
  };
}

function showDay(
  entries: Array<CombinedTimeEventInDayEntry>,
  where: { path?: string; open?: boolean; fromHour?: number } = {},
) {
  return renderWithProviders(
    <ViewAsCalendarTimeEventInDayColumn
      daysToTheLeft={0}
      rightNow={DateTime.fromISO("2026-06-15T07:00:00Z", { zone: "UTC" }).set({
        hour: where.fromHour ?? 7,
      })}
      showOnlyFromRightNowIfDaily={where.fromHour !== undefined}
      today={"2026-06-15" as ADate}
      timezone={UTC}
      date={"2026-06-15" as ADate}
      timeEventsInDay={entries}
      isAdding={false}
      overlapStyle="side-by-side"
    />,
    {
      path: where.path ?? "/app/workspace/calendar",
      // An event is open when its page is the leaf beside the calendar.
      handle: where.open ? { displayType: DisplayType.LEAF } : undefined,
      routes: [
        {
          path: "/app/workspace/calendar/schedule/event-in-day/new",
          Component: NewEvent,
        },
      ],
    },
  );
}

function NewEvent() {
  return <p data-testid="new-event">{useLocation().search}</p>;
}

/** The events of a day, one of each kind, an hour apart. */
function aDayOfEvents(): Array<CombinedTimeEventInDayEntry> {
  const dentist = anInDayEventEntry("5", "Dentist", "2026-06-15", "07:00", 60);
  return [
    { time_event_in_tz: dentist.time_event, entry: dentist },
    inDay("41", "BigPlan:std:3", "08:00", {
      big_plan: aBigPlan("3", "Move house"),
    }),
    inDay("42", "TodoTask:std:4", "10:00", {
      todo_task: aTodoTask("4", { name: "Buy milk" as never }),
      inbox_task: anInboxTask("8"),
    }),
    inDay("43", "Habit:std:5", "12:00", { habit: aHabit("5", "Meditate") }),
    inDay("44", "Chore:std:6", "14:00", {
      chore: aChore("6", "Sweep the porch"),
    }),
    inDay("45", "TimePlanActivity:std:7", "16:00", {
      time_plan_activity: anActivity("7", "BigPlan:std:3"),
      target_big_plan: aBigPlan("3", "Move house"),
    }),
  ];
}

const BOXES = [
  "schedule-event-in-day-block-5",
  "big-plan-event-in-day-block-3",
  "todo-task-event-in-day-block-4",
  "habit-event-in-day-block-5",
  "chore-event-in-day-block-6",
  "time-plan-activity-event-in-day-block-7",
];

/** The boxes of the day ringed as the one whose page is open. */
function ringed(): Array<string> {
  return BOXES.filter((id) =>
    getComputedStyle(document.getElementById(id)!).boxShadow.includes("inset"),
  );
}

describe("ViewAsCalendarTimeEventInDayColumn", () => {
  it("shows each kind of event of the day, linking to it", () => {
    showDay([
      inDay("41", "BigPlan:std:3", "08:00", {
        big_plan: aBigPlan("3", "Move house", {
          status: BigPlanStatus.IN_PROGRESS,
        }),
      }),
      inDay("42", "TodoTask:std:4", "10:00", {
        todo_task: aTodoTask("4", { name: "Buy milk" as never }),
        inbox_task: anInboxTask("8", { status: InboxTaskStatus.DONE }),
      }),
      inDay("43", "Habit:std:5", "12:00", { habit: aHabit("5", "Meditate") }),
      inDay("44", "Chore:std:6", "14:00", {
        chore: aChore("6", "Sweep the porch"),
      }),
      inDay("45", "TimePlanActivity:std:7", "16:00", {
        time_plan_activity: anActivity("7", "BigPlan:std:3"),
        target_big_plan: aBigPlan("3", "Move house"),
      }),
    ]);

    for (const [name, refId] of [
      [/🚧 Move house/u, "41"],
      [/✅ Buy milk/u, "42"],
      [/🔄 Meditate/u, "43"],
      [/🧹 Sweep the porch/u, "44"],
    ] as const) {
      expect(screen.getByRole("link", { name }).getAttribute("href")).toBe(
        `/app/workspace/calendar/time-event/in-day-block/${refId}`,
      );
    }
    expect(
      screen
        .getAllByRole("link")
        .some((link) =>
          link.getAttribute("href")?.endsWith("/in-day-block/45"),
        ),
    ).toBe(true);
  });

  it("shows a schedule event with its place", () => {
    const entry = anInDayEventEntry("5", "Dentist", "2026-06-15", "10:00", 60);
    showDay([
      {
        time_event_in_tz: entry.time_event,
        entry: { ...entry, location: { name: "The clinic" } } as typeof entry,
      },
    ]);

    expect(
      screen
        .getByRole("link", { name: /Dentist.*@The clinic/u })
        .getAttribute("href"),
    ).toBe("/app/workspace/calendar/schedule/event-in-day/5");
  });

  it("peeks at the events around one on a right click", () => {
    const dentist = anInDayEventEntry(
      "5",
      "Dentist",
      "2026-06-15",
      "10:00",
      60,
    );
    const yoga = anInDayEventEntry("6", "Yoga", "2026-06-15", "10:30", 60);
    showDay(
      [dentist, yoga].map((entry) => ({
        time_event_in_tz: entry.time_event,
        entry,
      })),
    );

    fireEvent.contextMenu(
      screen
        .getByRole("link", { name: /Dentist/u })
        .closest("[id^='schedule-event-in-day-']")!,
    );

    expect(screen.getByText("Around [10:00 - 11:00]")).toBeTruthy();
    expect(
      screen.getByText(/^1 other event overlapping it, or within/u),
    ).toBeTruthy();
    expect(screen.getAllByText(/Yoga/u).length).toBeGreaterThan(1);
  });
});

describe("the event whose page is open", () => {
  it.each([
    [
      "a schedule event",
      "/app/workspace/calendar/schedule/event-in-day/5",
      ["schedule-event-in-day-block-5"],
    ],
    [
      "a block of the calendar",
      "/app/workspace/calendar/time-event/in-day-block/43",
      ["habit-event-in-day-block-5"],
    ],
    [
      "an activity of a time plan",
      "/app/workspace/apps/time-plans/1/7",
      ["time-plan-activity-event-in-day-block-7"],
    ],
  ])("is ringed when it is %s", (_, path, open) => {
    showDay(aDayOfEvents(), { path, open: true });

    expect(ringed()).toEqual(open);
  });

  it("is ringed in every piece, when it runs past midnight", () => {
    const piece = inDay("51", "Chore:std:6", "22:00", {
      chore: aChore("6", "Sweep the porch"),
    });
    showDay(
      [
        {
          ...piece,
          split_from: {
            whole_time_event_in_tz: anInDayBlock({ ref_id: "50" as never }),
          } as CombinedTimeEventInDayEntry["split_from"],
        },
      ],
      {
        path: "/app/workspace/calendar/time-event/in-day-block/50",
        open: true,
      },
    );

    expect(
      getComputedStyle(document.getElementById("chore-event-in-day-block-6")!)
        .boxShadow,
    ).toContain("inset");
  });

  it("is none on the calendar itself", () => {
    showDay(aDayOfEvents());

    expect(ringed()).toEqual([]);
  });
});

describe("a double click on a day", () => {
  // An hour is 4rem of 16px; a click 2.5 hours down the day is at 02:30.
  const AT_02_30 = { clientY: 160 };

  function dayColumn(): HTMLElement {
    return document.getElementById("schedule-event-in-day-block-5")!
      .parentElement!;
  }

  it("starts a new event at the time clicked", async () => {
    showDay(aDayOfEvents(), { path: "/app/workspace/calendar?view=calendar" });

    fireEvent.doubleClick(dayColumn(), AT_02_30);

    const query = new URLSearchParams(
      (await screen.findByTestId("new-event")).textContent ?? "",
    );
    expect(query.get("view")).toBe("calendar");
    expect(query.get("sourceStartDate")).toBe("2026-06-15");
    expect(query.get("sourceStartTimeInDay")).toBe("02:30");
  });

  it.each([
    ["a new event", "/app/workspace/calendar/schedule/event-in-day/new"],
    ["a schedule event", "/app/workspace/calendar/schedule/event-in-day/5"],
    ["a block", "/app/workspace/calendar/time-event/in-day-block/43"],
    [
      "a time plan's new event",
      "/app/workspace/apps/time-plans/1/new-schedule-event-in-day",
    ],
  ])("moves %s being edited to the time clicked", async (_, path) => {
    showDay(aDayOfEvents(), { path });

    fireEvent.doubleClick(dayColumn(), AT_02_30);

    await waitFor(() =>
      expect(routeState().search).toContain("sourceStartTimeInDay=02%3A30"),
    );
    expect(routeState().pathname).toBe(path);
  });
});

describe("the rows of the schedule", () => {
  function showRows(row: ReactNode) {
    return renderWithProviders(
      <table>
        <tbody>
          <tr>{row}</tr>
        </tbody>
      </table>,
      { path: "/app/workspace/calendar" },
    );
  }

  it.each([
    [
      "a schedule event",
      (() => {
        const entry = aFullDaysEventEntry("7", "Conference", "2026-06-15", 2);
        return { time_event: entry.time_event, entry };
      })(),
      /Conference/u,
      "/app/workspace/calendar/schedule/event-full-days/7",
    ],
    [
      "a birthday",
      fullDays("Occasion:std:4", {
        contact: { ref_id: "2", name: "Grace" },
        occasion: { kind: OccasionKind.BIRTHDAY, name: "Birthday" },
        occasion_time_event: aFullDaysBlock({ ref_id: "12" as never }),
      }),
      /👨 Grace's Birthday/u,
      "/app/workspace/calendar/time-event/full-days-block/12",
    ],
    [
      "a vacation",
      fullDays("Vacation:std:4", { vacation: { name: "Summer in Crete" } }),
      /🌴 Summer in Crete/u,
      "/app/workspace/calendar/time-event/full-days-block/11",
    ],
    [
      "a big plan milestone",
      fullDays("BigPlanMilestone:std:4", {
        big_plan_milestone: { name: "Movers booked" },
      }),
      /🚩 Movers booked/u,
      "/app/workspace/calendar/time-event/full-days-block/11",
    ],
  ])("show %s all day, linking to it", (_, entry, name, href) => {
    showRows(
      <ViewAsScheduleTimeEventFullDaysRows
        entry={entry}
        isAdding={false}
        period={RecurringTaskPeriod.WEEKLY}
      />,
    );

    expect(screen.getByText("[All Day]")).toBeTruthy();
    expect(screen.getByRole("link", { name }).getAttribute("href")).toBe(href);
  });

  it.each([
    [0, "[07:00- 08:00]", /Dentist/u, "schedule/event-in-day/5"],
    [1, "[08:00- 09:00]", /Move house/u, "time-event/in-day-block/41"],
    [2, "[10:00- 11:00]", /Buy milk/u, "time-event/in-day-block/42"],
    [3, "[12:00- 13:00]", /🔄 Meditate/u, "time-event/in-day-block/43"],
    [4, "[14:00- 15:00]", /🧹 Sweep the porch/u, "time-event/in-day-block/44"],
    [5, "[16:00- 17:00]", /Move house/u, "time-event/in-day-block/45"],
  ])(
    "show event %i of the day at its time, linking to it",
    (index, time, name, href) => {
      showRows(
        <ViewAsScheduleTimeEventInDaysRows
          entry={aDayOfEvents()[index]}
          isAdding={false}
          period={RecurringTaskPeriod.DAILY}
        />,
      );

      expect(screen.getByText(time)).toBeTruthy();
      expect(screen.getByRole("link", { name }).getAttribute("href")).toBe(
        `/app/workspace/calendar/${href}`,
      );
    },
  );

  it("say what an event's buffers add to it", () => {
    const habit = aDayOfEvents()[3];
    showRows(
      <ViewAsScheduleTimeEventInDaysRows
        entry={{
          ...habit,
          time_event_in_tz: {
            ...habit.time_event_in_tz,
            buffer_before_mins: 10,
            buffer_after_mins: 5,
          },
        }}
        isAdding={false}
        period={RecurringTaskPeriod.DAILY}
      />,
    );

    expect(screen.getByText("+10m before, +5m after")).toBeTruthy();
  });

  it("do not link anywhere while an event is being added", () => {
    showRows(
      <ViewAsScheduleTimeEventInDaysRows
        entry={aDayOfEvents()[2]}
        isAdding
        period={RecurringTaskPeriod.DAILY}
      />,
    );

    expect(screen.getByText(/Buy milk/u)).toBeTruthy();
    expect(screen.queryByRole("link")).toBeNull();
  });
});

describe("a day shown from the hour it is now", () => {
  it("leaves out what was over before then", () => {
    showDay(aDayOfEvents(), { fromHour: 13 });

    expect(screen.queryByRole("link", { name: /Dentist/u })).toBeNull();
    expect(screen.queryByRole("link", { name: /Buy milk/u })).toBeNull();
    expect(screen.queryByRole("link", { name: /Meditate/u })).toBeNull();
    expect(screen.getByRole("link", { name: /Sweep the porch/u })).toBeTruthy();
  });

  it("shows none of a day whose events are all over", () => {
    showDay(aDayOfEvents(), { fromHour: 18 });

    expect(screen.queryAllByRole("link")).toEqual([]);
  });
});

describe("the buffers of an event", () => {
  function bands(): Array<Element> {
    return [...document.querySelectorAll("div")].filter((div) =>
      getComputedStyle(div).backgroundImage.includes("repeating-linear"),
    );
  }

  function withBuffers(
    startTime: string,
    before: number | null,
    after: number | null,
  ): CombinedTimeEventInDayEntry {
    const habit = inDay("43", "Habit:std:5", startTime, {
      habit: aHabit("5", "Meditate"),
    });
    return {
      ...habit,
      time_event_in_tz: {
        ...habit.time_event_in_tz,
        buffer_before_mins: before,
        buffer_after_mins: after,
      },
    };
  }

  it("are drawn before and after it", () => {
    showDay([withBuffers("12:00", 30, 15)]);

    expect(bands()).toHaveLength(2);
  });

  it("are drawn only as far as the day goes", () => {
    showDay([withBuffers("00:00", 30, 15)]);

    expect(bands()).toHaveLength(1);
  });

  it("are not drawn for an event with none", () => {
    showDay([withBuffers("12:00", null, null)]);

    expect(bands()).toEqual([]);
  });
});
