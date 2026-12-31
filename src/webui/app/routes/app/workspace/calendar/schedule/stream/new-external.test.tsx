import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  recordPosts,
} from "@jupiter/core/testing/route-page";
import { expectPost } from "@jupiter/core/testing/route-cases";
import { ScheduleStreamColor } from "@jupiter/webapi-client";

import * as page from "~/routes/app/workspace/calendar/schedule/stream/new-external";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH =
  "/app/workspace/calendar/schedule/stream/new-external?date=2026-06-15";
const FORM = {
  sourceIcalUrl: "https://calendar.example/work.ics",
  color: ScheduleStreamColor.BLUE,
};

describe("the page that follows an outside calendar", () => {
  it("makes the stream from the calendar's address and opens it", async () => {
    await expectPost(page.action, {
      path: PATH,
      form: FORM,
      calls: "schedule.scheduleStreamCreateForExternalIcal",
      with: {
        source_ical_url: "https://calendar.example/work.ics",
        color: ScheduleStreamColor.BLUE,
      },
      returns: { new_schedule_stream: { ref_id: "s" } },
      to: "/app/workspace/calendar/schedule/stream/s?date=2026-06-15",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.schedule.scheduleStreamCreateForExternalIcal.mockRejectedValue(
      makeApiError(
        422,
        validationErrorBody("source_ical_url", "Not a calendar"),
      ),
    );

    expect(await page.action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the new external schedule stream page, shown", () => {
  const NEW = "/app/workspace/calendar/schedule/stream/new-external";

  it("reads a stream from the iCal link one gives", async () => {
    const posts = recordPosts();
    const { user } = renderRoute(page, {
      path: PATH,
      pattern: NEW,
      loaderData: null,
      action: posts.action,
    });

    expect(
      await screen.findByText(/secret address in iCal format/u),
    ).toBeTruthy();
    await user.type(
      screen.getByRole("textbox", { name: "Source iCal URL" }),
      "https://calendar.example/work.ics",
    );
    await user.click(screen.getByRole("button", { name: "Create" }));

    await expect
      .poll(() => posts.last())
      .toMatchObject({
        intent: "create",
        sourceIcalUrl: "https://calendar.example/work.ics",
      });
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: NEW,
    error: "There was an error creating the schedule stream! Please try again!",
  });
});
