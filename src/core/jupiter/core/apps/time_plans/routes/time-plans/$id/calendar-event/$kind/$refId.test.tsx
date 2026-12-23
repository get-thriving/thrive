// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { OccasionKind } from "@jupiter/webapi-client";

import { makeApiError } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { noTagsOrContacts, withSummaries } from "#/core/testing/route-cases";
import { loader } from "#/core/apps/time_plans/routes/time-plans/$id/calendar-event/$kind/$refId";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

function load(kind: string) {
  return loader(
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
