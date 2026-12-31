// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { action } from "#/core/apps/time_plans/routes/time-plans/place-activity-time-event";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/place-activity-time-event";
const FORM = {
  timePlanActivityRefId: "7",
  startDate: "2026-06-15",
  startTimeInDay: "10:00",
  durationMins: "30",
  userTimezone: "Europe/Bucharest",
  bufferBeforeMins: "10",
};

function placing() {
  apiClient.timeEvents.timeEventInDayBlockCreateForTimePlanActivity.mockImplementation(
    (async (args: { time_plan_activity_ref_id: string }) => ({
      new_time_event: { ref_id: `e-${args.time_plan_activity_ref_id}` },
    })) as never,
  );
  return apiClient.timeEvents.timeEventInDayBlockCreateForTimePlanActivity;
}

describe("placing an activity in the calendar of a time plan", () => {
  it("makes a block for the activity, in UTC", async () => {
    const create = placing();

    expect(await action(actionArgs(PATH, FORM))).toEqual({
      theType: "no-error-some-data",
      data: { new_time_events: [{ ref_id: "e-7" }] },
    });
    expect(create).toHaveBeenCalledWith({
      time_plan_activity_ref_id: "7",
      start_date: "2026-06-15",
      start_time_in_day: "07:00",
      duration_mins: 30,
      buffer_before_mins: 10,
      buffer_after_mins: null,
    });
  });

  it("makes a block for each activity placed with it, all at the same time", async () => {
    const create = placing();

    const result = await action(
      actionArgs(PATH, {
        ...FORM,
        extraPlacements: JSON.stringify([
          { activityRefId: "8", durationMins: 15 },
          { activityRefId: "9", durationMins: 45 },
        ]),
      }),
    );

    expect(result).toEqual({
      theType: "no-error-some-data",
      data: { new_time_events: [{ ref_id: "e-8" }, { ref_id: "e-9" }] },
    });
    expect(create).toHaveBeenCalledTimes(2);
    expect(create).toHaveBeenLastCalledWith(
      expect.objectContaining({
        time_plan_activity_ref_id: "9",
        start_time_in_day: "07:00",
        duration_mins: 45,
      }),
    );
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timeEvents.timeEventInDayBlockCreateForTimePlanActivity.mockRejectedValue(
      makeApiError(422, validationErrorBody("start_time_in_day", "Not a time")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
