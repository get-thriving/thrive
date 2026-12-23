// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost, withSummaries } from "#/core/testing/route-cases";
import {
  action,
  loader,
} from "#/core/apps/time_plans/routes/time-plans/$id/new-schedule-event-in-day";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/tp/new-schedule-event-in-day";
const FORM = {
  scheduleStreamRefId: "st",
  userTimezone: "Europe/Bucharest",
  name: "Dentist",
  startDate: "2026-06-15",
  startTimeInDay: "09:30",
  durationMins: "60",
  bufferAfterMins: "15",
};

describe("the page that makes a calendar event from a time plan", () => {
  it("loads the calendars and the day asked for", async () => {
    withSummaries([], { schedule_streams: [{ ref_id: "st" }] });

    expect(await loader(loaderArgs(`${PATH}?date=2026-06-15`))).toEqual({
      date: "2026-06-15",
      allScheduleStreams: [{ ref_id: "st" }],
    });
  });

  it("makes the event, in UTC, and opens it in the plan as it was shown", async () => {
    await expectPost(action, {
      path: `${PATH}?time-plan%5Bview%5D=calendar&other=1`,
      params: { id: "tp" },
      form: FORM,
      calls: "schedule.scheduleEventInDayCreate",
      with: {
        schedule_stream_ref_id: "st",
        name: "Dentist",
        start_date: "2026-06-15",
        start_time_in_day: "06:30",
        duration_mins: 60,
        buffer_before_mins: null,
        buffer_after_mins: 15,
      },
      returns: { new_schedule_event_in_day: { ref_id: "ev" } },
      to: "/app/workspace/apps/time-plans/tp/calendar-event/schedule-event-in-day/ev?time-plan%5Bview%5D=calendar",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.schedule.scheduleEventInDayCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await action(actionArgs(PATH, FORM, { id: "tp" }))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
