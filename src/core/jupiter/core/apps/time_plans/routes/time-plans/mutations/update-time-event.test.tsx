// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action } from "#/core/apps/time_plans/routes/time-plans/mutations/update-time-event";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/mutations/update-time-event";

const FORM = {
  timeEventRefId: "9",
  userTimezone: "Europe/Bucharest",
  startDate: "2026-06-15",
  startTimeInDay: "10:00",
  durationMins: "45",
  bufferBeforeMins: "5",
  bufferAfterMins: "",
};

describe("moving a time event from a time plan", () => {
  it("saves the block, in UTC", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: FORM,
        calls: "timeEvents.timeEventInDayBlockUpdate",
        with: {
          ref_id: "9",
          start_date: { should_change: true, value: "2026-06-15" },
          start_time_in_day: { should_change: true, value: "07:00" },
          duration_mins: { should_change: true, value: 45 },
          buffer_before_mins: { should_change: true, value: 5 },
          buffer_after_mins: { should_change: true, value: null },
        },
        returns: { updated_time_event_in_day_block: { ref_id: "9" } },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: { updated_time_event_in_day_block: { ref_id: "9" } },
    });
  });

  it("sends an empty time for the WebAPI to refuse", async () => {
    const form: Record<string, string> = { ...FORM };
    delete form.startTimeInDay;

    await expectPost(action, {
      path: PATH,
      form,
      calls: "timeEvents.timeEventInDayBlockUpdate",
      with: expect.objectContaining({
        start_date: { should_change: true, value: "2026-06-15" },
        start_time_in_day: { should_change: true, value: "" },
      }),
      to: null,
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timeEvents.timeEventInDayBlockUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Not allowed")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
