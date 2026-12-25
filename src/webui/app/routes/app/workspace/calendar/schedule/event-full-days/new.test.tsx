import { screen } from "@testing-library/react";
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
} from "@jupiter/core/testing/route-page";
import {
  expectPost,
  locationOf,
  withSummaries,
} from "@jupiter/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "@jupiter/core/infra/create-and-another";
import { aStream } from "@jupiter/core/apps/schedule/testing/schedule";

import * as page from "~/routes/app/workspace/calendar/schedule/event-full-days/new";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH =
  "/app/workspace/calendar/schedule/event-full-days/new?date=2026-06-15&sourceStartDate=2026-06-14";
const FORM = {
  scheduleStreamRefId: "s",
  name: "Holiday",
  startDate: "2026-06-15",
  durationDays: "3",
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
          "/app/workspace/calendar/schedule/event-full-days/new?date=soon",
        ),
      ),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("makes the event and opens it, keeping the query", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: FORM,
      calls: "schedule.scheduleEventFullDaysCreate",
      with: {
        schedule_stream_ref_id: "s",
        name: "Holiday",
        start_date: "2026-06-15",
        duration_days: 3,
      },
      returns: { new_schedule_event_full_days: { ref_id: "e" } },
      to: "/app/workspace/calendar/schedule/event-full-days/e?date=2026-06-15&sourceStartDate=2026-06-14",
    });
  });

  it("comes back to make another", async () => {
    apiClient.schedule.scheduleEventFullDaysCreate.mockResolvedValue({
      new_schedule_event_full_days: { ref_id: "e" },
    } as never);

    const result = await page.action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }),
    );

    expect(locationOf(result)).toMatch(/event-full-days\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.schedule.scheduleEventFullDaysCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await page.action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the new schedule event page, shown", () => {
  function show() {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: "/app/workspace/calendar/schedule/event-full-days/new",
      loaderData: {
        date: "2026-06-15",
        allScheduleStreams: [aStream("s", "Personal"), aStream("w", "Work")],
      },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("makes an event of the days one picks in the first stream", async () => {
    const { posts, user } = show();

    expect(await screen.findByDisplayValue("2026-06-15")).toBeTruthy();
    await user.type(screen.getByRole("textbox", { name: "Name" }), "Holiday");
    await user.click(screen.getByRole("button", { name: "7d" }));
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "create",
        scheduleStreamRefId: "s",
        name: "Holiday",
        startDate: "2026-06-15",
        durationDays: "7",
      });
  });

  it.each([
    ["3d", "3"],
    ["1d", "1"],
  ])("takes %s at a click", async (button, days) => {
    const { user } = show();

    await user.click(await screen.findByRole("button", { name: "7d" }));
    await user.click(screen.getByRole("button", { name: button }));

    expect(
      screen.getByRole("spinbutton", { name: "Duration (Days)" }),
    ).toHaveValue(Number(days));
  });

  it("takes the days one types", async () => {
    const { posts, user } = show();

    const days = await screen.findByRole("spinbutton", {
      name: "Duration (Days)",
    });
    await user.clear(days);
    await user.type(days, "12");
    await user.click(screen.getByRole("button", { name: "Create & Another" }));

    await expect.poll(() => posts.last()).toMatchObject({ durationDays: "12" });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: "/app/workspace/calendar/schedule/event-full-days/new",
    error: "There was an error creating the event full days! Please try again!",
  });
});
