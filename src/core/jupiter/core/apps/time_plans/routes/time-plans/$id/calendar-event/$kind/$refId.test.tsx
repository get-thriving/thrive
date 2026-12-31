import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { OccasionKind } from "@jupiter/webapi-client";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { noTagsOrContacts, withSummaries } from "#/core/testing/route-cases";
import * as page from "#/core/apps/time_plans/routes/time-plans/$id/calendar-event/$kind/$refId";
import {
  aStream,
  aFullDaysEvent,
  anInDayEvent,
} from "#/core/apps/schedule/testing/schedule";
import { aFullDaysBlock as someFullDaysBlock } from "#/core/common/sub/time_events/testing/full-days-entry";
import { anInDayBlock } from "#/core/common/sub/time_events/testing/in-day-entry";
import { renderRoute } from "#/core/testing/render";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

function load(kind: string) {
  return page.loader(
    loaderArgs(`/app/workspace/apps/time-plans/tp/calendar-event/${kind}/e`, {
      id: "tp",
      kind,
      refId: "e",
    }),
  );
}

function withScheduleSummaries(streams: unknown[]) {
  withSummaries([], { schedule_streams: streams });
  noTagsOrContacts();
}

function aFullDaysBlock(owner: string, name = "Block") {
  return {
    ref_id: "e",
    owner,
    name,
    archived: false,
    start_date: "2026-03-12",
  };
}

describe("a calendar event in a time plan", () => {
  it("loads an event of a calendar, with the calendars to move it to", async () => {
    withScheduleSummaries([{ ref_id: "st" }]);
    apiClient.schedule.scheduleEventInDayLoad.mockResolvedValue({
      schedule_event_in_day: { ref_id: "e", archived: false },
      time_event_in_day_block: { ref_id: "b" },
      schedule_stream: { ref_id: "st" },
      tags: [],
      owner: { ref_id: "ada" },
    } as never);

    expect(await load("schedule-event-in-day")).toMatchObject({
      kind: "schedule-event-in-day",
      refId: "e",
      archived: false,
      originalPath:
        "/app/workspace/calendar/schedule/event-in-day/e?timePlanRefId=tp",
      scheduleEventInDay: { ref_id: "e" },
      timeEventInDayBlock: { ref_id: "b" },
      extras: {
        allScheduleStreams: [{ ref_id: "st" }],
        contacts: [],
        location: null,
      },
    });
  });

  it("adds a shared calendar it is on to the calendars", async () => {
    withScheduleSummaries([{ ref_id: "mine" }]);
    apiClient.schedule.scheduleEventFullDaysLoad.mockResolvedValue({
      schedule_event_full_days: { ref_id: "e", archived: true },
      time_event_full_days_block: { ref_id: "b" },
      schedule_stream: { ref_id: "shared" },
      tags: [],
      owner: { ref_id: "bob" },
    } as never);

    expect(await load("schedule-event-full-days")).toMatchObject({
      archived: true,
      scheduleEventFullDays: { ref_id: "e" },
      extras: {
        allScheduleStreams: [{ ref_id: "mine" }, { ref_id: "shared" }],
      },
    });
  });

  it.each([
    [{ schedule_event: { name: "Dentist" } }, "Dentist"],
    [{ big_plan: { name: "Move" } }, "Move"],
    [{ todo_task: { name: "Write" } }, "Write"],
    [{ habit: { name: "Run" } }, "Run"],
    [{ chore: { name: "Sweep" } }, "Sweep"],
    [{}, "Block"],
  ])("names a block after what it is for: %j", async (owner, name) => {
    apiClient.timeEvents.timeEventInDayBlockLoad.mockResolvedValue({
      in_day_block: { ref_id: "e", name: "Block", archived: false },
      ...owner,
    } as never);

    expect(await load("time-event-in-day-block")).toMatchObject({
      name,
      inDayBlock: { ref_id: "e" },
    });
  });

  it.each([
    ["target_habit_stack", "Morning"],
    ["target_chore_stack", "Saturday"],
  ])("names a block of an activity after its %s", async (target, name) => {
    apiClient.timeEvents.timeEventInDayBlockLoad.mockResolvedValue({
      in_day_block: { ref_id: "e", name: "Block", archived: false },
      time_plan_activity: { ref_id: "a" },
    } as never);
    apiClient.timePlans.timePlanActivityLoadTarget.mockResolvedValue({
      time_plan_activity: { ref_id: "a" },
      [target]: { name, archived: false },
    } as never);

    expect(await load("time-event-in-day-block")).toMatchObject({ name });
  });

  it("names a birthday after the person", async () => {
    apiClient.timeEvents.timeEventFullDaysBlockLoad.mockResolvedValue({
      full_days_block: aFullDaysBlock("Occasion:std:o"),
      contact: { name: "Bob" },
      occasion: { kind: OccasionKind.BIRTHDAY, name: "Birthday" },
      person: { ref_id: "p" },
    } as never);

    expect(await load("time-event-full-days-block")).toMatchObject({
      name: "Bob's Birthday on '26'",
      person: { ref_id: "p" },
      bigPlan: undefined,
    });
  });

  it.each([
    ["Vacation:std:v", { vacation: { name: "Beach" } }, "Beach"],
    [
      "BigPlanMilestone:std:m",
      { big_plan_milestone: { name: "Halfway" }, big_plan: { ref_id: "b" } },
      "Halfway",
    ],
    [
      "ScheduleEventFullDays:std:s",
      { schedule_event: { name: "Conference" } },
      "Conference",
    ],
    ["Vacation:std:v", {}, "Block"],
  ])("names a full days block of %s after it", async (owner, extra, name) => {
    apiClient.timeEvents.timeEventFullDaysBlockLoad.mockResolvedValue({
      full_days_block: aFullDaysBlock(owner),
      ...extra,
    } as never);

    expect(await load("time-event-full-days-block")).toMatchObject({ name });
  });

  it("is not found for an event that is not there", async () => {
    apiClient.timeEvents.timeEventInDayBlockLoad.mockRejectedValue(
      makeApiError(404),
    );

    await expect(load("time-event-in-day-block")).rejects.toMatchObject({
      status: 404,
    });
  });

  it("refuses a kind of event there is not", async () => {
    await expect(load("journal")).rejects.toMatchObject({ status: 400 });
  });
});

const PATTERN =
  "/app/workspace/apps/time-plans/:id/calendar-event/:kind/:refId";
const EXTRAS = {
  allScheduleStreams: [aStream("1", "Personal")],
  tags: [],
  contacts: [],
  location: null,
  allTags: [],
  allContacts: [],
};

function show(kind: string, details: object, query = "") {
  return renderRoute(page, {
    path: `/app/workspace/apps/time-plans/tp/calendar-event/${kind}/e${query}`,
    pattern: PATTERN,
    loaderData: {
      kind,
      refId: "e",
      archived: false,
      originalPath: "/app/workspace/the-original",
      ...details,
    },
  });
}

function field(name: string): HTMLInputElement {
  return document.querySelector(`input[name="${name}"]`) as HTMLInputElement;
}

describe("the page", () => {
  it("shows an event of a calendar in a day, to look at only", async () => {
    show(
      "schedule-event-in-day",
      {
        scheduleEventInDay: anInDayEvent("e"),
        timeEventInDayBlock: anInDayBlock({
          buffer_before_mins: 10,
          buffer_after_mins: 5,
        } as never),
        extras: { ...EXTRAS, owner: { ref_id: "1", name: "Ada Lovelace" } },
      },
      "?time-plan%5Bview%5D=calendar",
    );

    expect(await screen.findByDisplayValue("Dentist")).toBeTruthy();
    expect(field("startDate")).toHaveValue("2026-06-15");
    expect(
      screen.getByRole("link", { name: /Open original/u }),
    ).toHaveAttribute("href", "/app/workspace/the-original");
    expect(screen.getByRole("link", { name: "Close" })).toHaveAttribute(
      "href",
      "/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar",
    );
  });

  it("shows an event of a calendar in a day without buffers", async () => {
    show("schedule-event-in-day", {
      scheduleEventInDay: anInDayEvent("e"),
      timeEventInDayBlock: anInDayBlock(),
      extras: EXTRAS,
    });

    expect(await screen.findByDisplayValue("Dentist")).toBeTruthy();
  });

  it("shows an event of a calendar of whole days", async () => {
    show("schedule-event-full-days", {
      scheduleEventFullDays: aFullDaysEvent("e"),
      timeEventFullDaysBlock: someFullDaysBlock({
        owner: "ScheduleEventFullDays:std:e",
      } as never),
      extras: EXTRAS,
    });

    expect(await screen.findByDisplayValue("Conference")).toBeTruthy();
    expect(screen.getByRole("link", { name: /Open original/u })).toBeTruthy();
  });

  it("shows a block of time in a day", async () => {
    show("time-event-in-day-block", {
      name: "Run",
      inDayBlock: anInDayBlock({
        owner: "Habit:std:3",
        buffer_after_mins: 5,
      } as never),
    });

    expect(await screen.findByDisplayValue("Run")).toBeTruthy();
    expect(field("startDate")).toHaveValue("2026-06-15");
    expect(field("startTimeInDay")).toHaveValue("09:30");
    expect(field("durationMins")).toHaveValue(45);
  });

  it("shows a block of time in a day without buffers", async () => {
    show("time-event-in-day-block", {
      name: "Run",
      inDayBlock: anInDayBlock({ owner: "Habit:std:3" } as never),
    });

    expect(await screen.findByDisplayValue("Run")).toBeTruthy();
  });

  it.each([
    [1, "1d"],
    [3, "3d"],
    [7, "7d"],
  ])("shows a block of %i whole days", async (days, button) => {
    show("time-event-full-days-block", {
      name: "Beach",
      fullDaysBlock: someFullDaysBlock({ duration_days: days }),
    });

    expect(await screen.findByDisplayValue("Beach")).toBeTruthy();
    expect(field("startDate")).toHaveValue("2026-06-01");
    expect(field("durationDays")).toHaveValue(days);
    expect(screen.getByRole("button", { name: button })).toHaveClass(
      "MuiButton-contained",
    );
  });

  it.each([
    [404, "Could not find calendar event e in time plan tp!"],
    [
      500,
      "There was an error loading calendar event e in time plan tp! Please try again!",
    ],
  ])("says so when the event fails to load with %i", async (status, text) => {
    renderRoute(page, {
      path: "/app/workspace/apps/time-plans/tp/calendar-event/time-event-in-day-block/e",
      pattern: PATTERN,
      loader: () => {
        throw new Response("", { status });
      },
    });

    expect(await screen.findByText(text)).toBeTruthy();
  });
});
