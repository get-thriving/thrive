import { fireEvent, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
  untilSettled,
} from "@jupiter/core/testing/route-page";
import {
  expectPost,
  locationOf,
  withSummaries,
} from "@jupiter/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "@jupiter/core/infra/create-and-another";
import { aStream } from "@jupiter/core/apps/schedule/testing/schedule";

import * as page from "~/routes/app/workspace/calendar/schedule/event-in-day/new";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH =
  "/app/workspace/calendar/schedule/event-in-day/new?date=2026-06-15&sourceStartDate=2026-06-14";
const FORM = {
  scheduleStreamRefId: "s",
  userTimezone: "Europe/Bucharest",
  name: "Gym",
  startDate: "2026-06-15",
  startTimeInDay: "10:00",
  durationMins: "60",
  bufferBeforeMins: "10",
  bufferAfterMins: "",
};

describe("the new schedule event page", () => {
  it("loads the streams to put it in, and the day asked for", async () => {
    withSummaries([], { schedule_streams: [{ ref_id: "s" }] });

    expect(await page.loader(loaderArgs(PATH))).toEqual({
      date: "2026-06-15",
      allScheduleStreams: [{ ref_id: "s" }],
    });
    expect(apiClient.application.getSummaries).toHaveBeenCalledWith({
      include_schedule_streams: true,
    });
  });

  it("refuses a day that is not one", async () => {
    await expect(
      page.loader(
        loaderArgs(
          "/app/workspace/calendar/schedule/event-in-day/new?date=soon",
        ),
      ),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("makes the event and opens it, keeping the query", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: FORM,
      calls: "schedule.scheduleEventInDayCreate",
      with: {
        schedule_stream_ref_id: "s",
        name: "Gym",
        start_date: "2026-06-15",
        start_time_in_day: "07:00",
        duration_mins: 60,
        buffer_before_mins: 10,
        buffer_after_mins: null,
      },
      returns: { new_schedule_event_in_day: { ref_id: "e" } },
      to: "/app/workspace/calendar/schedule/event-in-day/e?date=2026-06-15&sourceStartDate=2026-06-14",
    });
  });

  it("comes back to make another", async () => {
    apiClient.schedule.scheduleEventInDayCreate.mockResolvedValue({
      new_schedule_event_in_day: { ref_id: "e" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }),
    );

    expect(locationOf(result)).toMatch(/event-in-day\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.schedule.scheduleEventInDayCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await page.action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the new schedule event in day page, shown", () => {
  const NEW = "/app/workspace/calendar/schedule/event-in-day/new";

  function show(path = PATH) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path,
      pattern: NEW,
      loaderData: {
        date: "2026-06-15",
        allScheduleStreams: [aStream("s", "Personal"), aStream("w", "Work")],
      },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("makes an event from now in the first stream, of the length picked", async () => {
    const { posts, user } = show();

    await untilSettled("sourceDurationMins");
    await user.type(
      await screen.findByRole("textbox", { name: "Name" }),
      "Gym",
    );
    await user.click(screen.getByRole("button", { name: "60m" }));
    await untilSettled("sourceDurationMins=60");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "create",
        scheduleStreamRefId: "s",
        name: "Gym",
        userTimezone: "UTC",
        durationMins: "60",
      });
  });

  it("starts where the calendar slot it was opened from starts", async () => {
    const { posts, user } = show(
      `${NEW}?sourceStartDate=2026-06-16&sourceStartTimeInDay=09:30&sourceDurationMins=90`,
    );

    expect(await screen.findByDisplayValue("2026-06-16")).toBeTruthy();
    expect(screen.getByDisplayValue("09:30")).toBeTruthy();
    await untilSettled("sourceDurationMins");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        startDate: "2026-06-16",
        startTimeInDay: "09:30",
        durationMins: "90",
      });
  });

  it("takes the date and time one types", async () => {
    const { posts, user } = show(NEW);

    await untilSettled("sourceDurationMins");
    const date = document.querySelector<HTMLInputElement>(
      "input[name='startDate']",
    )!;
    const time = document.querySelector<HTMLInputElement>(
      "input[name='startTimeInDay']",
    )!;
    // Each change writes the query, and the form waits for it.
    fireEvent.change(date, { target: { value: "2026-07-01" } });
    await untilSettled("sourceStartDate=2026-07-01");
    fireEvent.change(time, { target: { value: "14:00" } });
    await untilSettled("sourceDurationMins");
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        startDate: "2026-07-01",
        startTimeInDay: "14:00",
      });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: NEW,
    error: "There was an error creating the event in day! Please try again!",
  });
});
