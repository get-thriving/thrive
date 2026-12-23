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
import { fireEvent, screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { aBigPlan } from "#/core/apps/big_plans/testing/big-plan";
import {
  bigPlanNameForEvent,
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
import { renderWithProviders } from "#/core/testing/render";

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

function showDay(entries: Array<CombinedTimeEventInDayEntry>) {
  return renderWithProviders(
    <ViewAsCalendarTimeEventInDayColumn
      daysToTheLeft={0}
      rightNow={DateTime.fromISO("2026-06-15T07:00:00Z")}
      today={"2026-06-15" as ADate}
      timezone={UTC}
      date={"2026-06-15" as ADate}
      timeEventsInDay={entries}
      isAdding={false}
      overlapStyle="side-by-side"
    />,
    { path: "/app/workspace/calendar" },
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
