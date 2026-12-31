import { act, fireEvent, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "#/core/testing/route-args";
import { expectPost, withSummaries } from "#/core/testing/route-cases";
import { renderRoute } from "#/core/testing/render";
import * as page from "#/core/apps/time_plans/routes/time-plans/$id/new-schedule-event-in-day";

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

    expect(await page.loader(loaderArgs(`${PATH}?date=2026-06-15`))).toEqual({
      date: "2026-06-15",
      allScheduleStreams: [{ ref_id: "st" }],
    });
  });

  it("makes the event, in UTC, and opens it in the plan as it was shown", async () => {
    await expectPost(page.action, {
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

  it("makes an event with no time for the WebAPI to refuse", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: { id: "tp" },
      form: Object.fromEntries(
        Object.entries(FORM).filter(([name]) => name !== "startTimeInDay"),
      ),
      calls: "schedule.scheduleEventInDayCreate",
      with: expect.objectContaining({ start_time_in_day: "" }),
      returns: { new_schedule_event_in_day: { ref_id: "ev" } },
      to: "/app/workspace/apps/time-plans/tp/calendar-event/schedule-event-in-day/ev",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.schedule.scheduleEventInDayCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(actionArgs(PATH, FORM, { id: "tp" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

function field(name: string): HTMLInputElement {
  return document.querySelector(`input[name="${name}"]`) as HTMLInputElement;
}

const STREAMS = [
  { ref_id: "st", name: "Personal", color: "blue" },
  { ref_id: "wk", name: "Work", color: "green" },
];

function show(query = "date=2026-06-15", actionResult?: unknown) {
  return renderRoute(page, {
    path: `${PATH}?time-plan%5Bview%5D=calendar&${query}`,
    pattern: "/app/workspace/apps/time-plans/:id/new-schedule-event-in-day",
    loaderData: {
      date: query.includes("date=") ? "2026-06-15" : undefined,
      allScheduleStreams: STREAMS,
    },
    action: actionResult === undefined ? undefined : () => actionResult,
  });
}

describe("the page", () => {
  it("starts on the day asked for, in the first calendar", async () => {
    show();

    expect(await screen.findByRole("button", { name: "Create" })).toBeEnabled();
    expect(field("startDate")).toHaveValue("2026-06-15");
    expect(field("durationMins")).toHaveValue(30);
    expect(field("scheduleStreamRefId")).toHaveValue("st");
    expect(field("userTimezone")).toHaveValue("UTC");
    expect(
      screen.getByRole("link", { name: "Close" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/time-plans/tp?time-plan%5Bview%5D=calendar");
  });

  it("starts today without a day", async () => {
    show("");

    await screen.findByRole("button", { name: "Create" });
    expect(field("startDate").value).toMatch(/^\d{4}-\d{2}-\d{2}$/u);
  });

  it("starts where the event it copies is, for as long", async () => {
    show(
      "sourceStartDate=2026-06-17&sourceStartTimeInDay=08:15&sourceDurationMins=45",
    );

    await screen.findByRole("button", { name: "Create" });
    expect(field("startDate")).toHaveValue("2026-06-17");
    expect(field("startTimeInDay")).toHaveValue("08:15");
    expect(field("durationMins")).toHaveValue(45);
  });

  it("changes the day, the time and how long", async () => {
    const { user } = show();
    await screen.findByRole("button", { name: "Create" });

    // The page keeps what it shows in the address, and takes it back from
    // there: each change waits for that to be done.
    async function settled() {
      await act(() => new Promise((resolve) => setTimeout(resolve, 50)));
    }
    await settled();
    fireEvent.change(field("startDate"), { target: { value: "2026-06-18" } });
    await settled();
    fireEvent.change(field("startTimeInDay"), { target: { value: "07:45" } });
    await settled();
    await user.clear(field("durationMins"));
    await settled();

    expect(field("startDate")).toHaveValue("2026-06-18");
    expect(field("startTimeInDay")).toHaveValue("07:45");
    expect(field("durationMins")).toHaveValue(0);
  });

  it("says so when it fails", async () => {
    renderRoute(page, {
      path: `${PATH}?time-plan%5Bview%5D=calendar`,
      pattern: "/app/workspace/apps/time-plans/:id/new-schedule-event-in-day",
      loader: () => {
        throw new Response("", { status: 500 });
      },
    });

    expect(
      await screen.findByText(
        "There was an error creating the event in day! Please try again!",
      ),
    ).toBeTruthy();
  });
});
