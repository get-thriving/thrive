import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import { itExplainsLoadErrors } from "@jupiter/core/testing/route-page";
import { expectPost } from "@jupiter/core/testing/route-cases";

import * as page from "~/routes/app/workspace/calendar/time-event/in-day-block/new-for-habit-stack";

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

    expect(await page.loader(loaderArgs(PATH))).toEqual({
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

      await expect(page.loader(loaderArgs(path))).rejects.toMatchObject({
        status: 400,
      });
      await expect(page.action(actionArgs(path, FORM))).rejects.toMatchObject({
        status: 400,
      });
      expect(
        apiClient.timeEvents.timeEventInDayBlockCreateForHabitStack,
      ).not.toHaveBeenCalled();
    },
  );

  it("makes the time block, in UTC, and goes back to what it is for", async () => {
    await expectPost(page.action, {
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
    await expectPost(page.action, {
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

    expect(await page.action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the page that puts a habit stack in the calendar, shown", () => {
  it.each([
    ["makes a block for", false],
    ["only shows", true],
  ])("%s what is there, archived: %s", async (_, archived) => {
    renderRoute(page, {
      path: PATH,
      pattern: BASE,
      loaderData: {
        date: "2026-06-15",
        habitStack: { ref_id: "h", name: "Walk", archived },
      },
    });

    expect(await screen.findByDisplayValue("Walk")).toBeTruthy();
    expect(
      document.querySelector<HTMLInputElement>("input[name='startDate']"),
    ).toHaveProperty("disabled", archived);
  });

  it("loads for a block in a time plan's activity", async () => {
    apiClient.habits.habitStackLoad.mockResolvedValue({} as never);

    await expect(
      page.loader(
        loaderArgs(
          `${BASE}?habitStackRefId=h&timePlanReason=for-time-plan&timePlanRefId=tp&timePlanActivityRefId=a`,
        ),
      ),
    ).resolves.toBeTruthy();
  });

  it("needs the activity of the time plan it puts the block in", async () => {
    apiClient.habits.habitStackLoad.mockResolvedValue({} as never);

    await expect(
      page.loader(
        loaderArgs(
          `${BASE}?habitStackRefId=h&timePlanReason=for-time-plan&timePlanRefId=tp`,
        ),
      ),
    ).rejects.toMatchObject({ status: 400 });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: BASE,
    error: "There was an error creating the event in day! Please try again!",
  });
});
