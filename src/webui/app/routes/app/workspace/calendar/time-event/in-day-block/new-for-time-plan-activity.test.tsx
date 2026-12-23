// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";

import {
  action,
  loader,
} from "~/routes/app/workspace/calendar/time-event/in-day-block/new-for-time-plan-activity";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH =
  "/app/workspace/calendar/time-event/in-day-block/new-for-time-plan-activity?timePlanRefId=tp&timePlanActivityRefId=a&date=2026-06-15";
const FORM = {
  userTimezone: "Europe/Bucharest",
  startDate: "2026-06-15",
  startTimeInDay: "10:00",
  durationMins: "30",
  bufferBeforeMins: "5",
  bufferAfterMins: "",
};
const EVENT = {
  start_date: "2026-06-15",
  start_time_in_day: "07:00",
  duration_mins: 30,
  buffer_before_mins: 5,
  buffer_after_mins: null,
};

describe("the page that puts a time plan activity in the calendar", () => {
  it("loads the activity and its target", async () => {
    apiClient.timePlans.timePlanActivityLoadTarget.mockResolvedValue({
      time_plan_activity: { ref_id: "a" },
      target_habit: { ref_id: "h" },
    } as never);

    expect(await loader(loaderArgs(PATH))).toMatchObject({
      date: "2026-06-15",
      timePlanActivity: { ref_id: "a" },
      targetHabit: { ref_id: "h" },
    });
  });

  it("needs the time plan and the activity", async () => {
    await expect(
      loader(
        loaderArgs(
          "/app/workspace/calendar/time-event/in-day-block/new-for-time-plan-activity?timePlanRefId=tp",
        ),
      ),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("makes one block for the activity and goes back to it", async () => {
    apiClient.timePlans.timePlanActivityLoadTarget.mockResolvedValue({
      time_plan_activity: { ref_id: "a", target: "InboxTask:std:t" },
    } as never);

    await expectPost(action, {
      path: PATH,
      form: FORM,
      calls: "timeEvents.timeEventInDayBlockCreateForTimePlanActivity",
      with: { time_plan_activity_ref_id: "a", ...EVENT },
      to: "/app/workspace/apps/time-plans/tp/a",
    });
  });

  it("makes a block for each habit of a stack that the plan has", async () => {
    apiClient.timePlans.timePlanActivityLoadTarget.mockResolvedValue({
      time_plan_activity: { ref_id: "a", target: "HabitStack:std:s" },
      target_habit_stack: { ref_id: "s" },
      habit_stack_members: [
        { ref_id: "h1", stack_ref_id: "s" },
        { ref_id: "h2", stack_ref_id: "s" },
      ],
    } as never);
    apiClient.timePlans.timePlanLoad.mockResolvedValue({
      activities: [
        { ref_id: "a1", target: "Habit:std:h1", archived: false },
        { ref_id: "a2", target: "Habit:std:h2", archived: false },
        { ref_id: "a3", target: "Habit:std:h3", archived: false },
      ],
    } as never);
    apiClient.timeEvents.timeEventInDayBlockCreateForTimePlanActivity.mockResolvedValue(
      {} as never,
    );

    await action(actionArgs(PATH, FORM));

    const made =
      apiClient.timeEvents.timeEventInDayBlockCreateForTimePlanActivity.mock.calls.map(
        ([args]) => args?.time_plan_activity_ref_id,
      );
    expect(made).toEqual(["a1", "a2"]);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timePlans.timePlanActivityLoadTarget.mockRejectedValue(
      makeApiError(422, validationErrorBody("body", "Archived")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
