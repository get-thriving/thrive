// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs } from "@jupiter/core/testing/route-args";
import { expectPost } from "@jupiter/core/testing/route-cases";
import { ScheduleStreamColor } from "@jupiter/webapi-client";

import { action } from "~/routes/app/workspace/calendar/schedule/stream/new-external";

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
    await expectPost(action, {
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

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
