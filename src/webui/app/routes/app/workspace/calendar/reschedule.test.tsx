// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import { action } from "~/routes/app/workspace/calendar/reschedule";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/calendar/reschedule";
const MOVE = {
  startDate: "2026-06-15",
  startTimeInDay: "10:00",
  durationMins: "45",
  userTimezone: "Europe/Bucharest",
};
const UNCHANGED = { should_change: false };

describe("dragging an event to another time on the calendar", () => {
  it("moves a schedule event, in UTC, and gives back what changed", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: { kind: "schedule-event-in-day", refId: "e", ...MOVE },
        calls: "schedule.scheduleEventInDayUpdate",
        with: {
          ref_id: "e",
          name: UNCHANGED,
          start_date: { should_change: true, value: "2026-06-15" },
          start_time_in_day: { should_change: true, value: "07:00" },
          duration_mins: { should_change: true, value: 45 },
          buffer_before_mins: UNCHANGED,
          buffer_after_mins: UNCHANGED,
        },
        returns: {
          updated_time_event_in_day_block: { ref_id: "b" },
          updated_schedule_event_in_day: { ref_id: "e" },
        },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: {
        updated_time_event_in_day_block: { ref_id: "b" },
        updated_schedule_event_in_day: { ref_id: "e" },
      },
    });
  });

  it("moves the time block of a task, keeping its length", async () => {
    const move: Record<string, string> = { ...MOVE };
    delete move.durationMins;

    expect(
      await expectPost(action, {
        path: PATH,
        form: { kind: "time-event-in-day-block", refId: "b", ...move },
        calls: "timeEvents.timeEventInDayBlockUpdate",
        with: {
          ref_id: "b",
          start_date: { should_change: true, value: "2026-06-15" },
          start_time_in_day: { should_change: true, value: "07:00" },
          duration_mins: UNCHANGED,
          buffer_before_mins: UNCHANGED,
          buffer_after_mins: UNCHANGED,
        },
        returns: { updated_time_event_in_day_block: { ref_id: "b" } },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: {
        updated_time_event_in_day_block: { ref_id: "b" },
        updated_schedule_event_in_day: null,
      },
    });
  });

  it("refuses a kind of event it does not know", async () => {
    await expect(
      action(actionArgs(PATH, { kind: "birthday", refId: "e", ...MOVE })),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.schedule.scheduleEventInDayUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("duration_mins", "Too long")),
    );

    expect(
      await action(
        actionArgs(PATH, {
          kind: "schedule-event-in-day",
          refId: "e",
          ...MOVE,
        }),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
