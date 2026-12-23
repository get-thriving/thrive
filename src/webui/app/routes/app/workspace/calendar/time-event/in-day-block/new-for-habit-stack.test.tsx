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
} from "~/routes/app/workspace/calendar/time-event/in-day-block/new-for-habit-stack";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const BASE =
  "/app/workspace/calendar/time-event/in-day-block/new-for-habit-stack";
const PATH = `${BASE}?habitStackRefId=h&date=2026-06-15`;
const FOR_PLAN = `${BASE}?habitStackRefId=h&timePlanReason=for-time-plan&timePlanRefId=tp&timePlanActivityRefId=a`;
const FORM = {
  userTimezone: "Europe/Bucharest",
  startDate: "2026-06-15",
  startTimeInDay: "10:00",
  durationMins: "30",
  bufferBeforeMins: "5",
  bufferAfterMins: "",
};

describe("the page that puts a habit stack in the calendar", () => {
  it("loads what it is for, and the day asked for", async () => {
    apiClient.habits.habitStackLoad.mockResolvedValue({
      habit_stack: { ref_id: "h" },
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({
      date: "2026-06-15",
      habitStack: { ref_id: "h" },
    });
    expect(apiClient.habits.habitStackLoad).toHaveBeenCalledWith({
      ref_id: "h",
      allow_archived: true,
    });
  });

  it.each([
    `${BASE}?habitStackRefId=h&timePlanReason=for-time-plan&timePlanActivityRefId=a`,
    `${BASE}?habitStackRefId=h&timePlanReason=for-time-plan&timePlanRefId=tp`,
  ])(
    "refuses to open for a time plan without saying which: %s",
    async (path) => {
      apiClient.habits.habitStackLoad.mockResolvedValue({
        habit_stack: { ref_id: "h" },
      } as never);

      await expect(loader(loaderArgs(path))).rejects.toMatchObject({
        status: 400,
      });
      await expect(action(actionArgs(path, FORM))).rejects.toMatchObject({
        status: 400,
      });
      expect(
        apiClient.timeEvents.timeEventInDayBlockCreateForHabitStack,
      ).not.toHaveBeenCalled();
    },
  );

  it("makes the time block, in UTC, and goes back to what it is for", async () => {
    await expectPost(action, {
      path: PATH,
      form: FORM,
      calls: "timeEvents.timeEventInDayBlockCreateForHabitStack",
      with: {
        habit_stack_ref_id: "h",
        start_date: "2026-06-15",
        start_time_in_day: "07:00",
        duration_mins: 30,
        buffer_before_mins: 5,
        buffer_after_mins: null,
      },
      to: "/app/workspace/apps/habits/stacks/h",
    });
  });

  it("goes back to the time plan activity that asked for it", async () => {
    await expectPost(action, {
      path: FOR_PLAN,
      form: FORM,
      calls: "timeEvents.timeEventInDayBlockCreateForHabitStack",
      with: expect.objectContaining({ habit_stack_ref_id: "h" }),
      to: "/app/workspace/apps/time-plans/tp/a",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timeEvents.timeEventInDayBlockCreateForHabitStack.mockRejectedValue(
      makeApiError(422, validationErrorBody("duration_mins", "Too long")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
