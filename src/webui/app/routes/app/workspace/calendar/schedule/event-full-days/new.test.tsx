// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import {
  expectPost,
  locationOf,
  withSummaries,
} from "@jupiter/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "@jupiter/core/infra/create-and-another";

import {
  action,
  loader,
} from "~/routes/app/workspace/calendar/schedule/event-full-days/new";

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

    expect(await loader(loaderArgs(PATH))).toEqual({
      date: "2026-06-15",
      allScheduleStreams: [{ ref_id: "s" }],
    });
    expect(apiClient.application.getSummaries).toHaveBeenCalledWith({
      include_schedule_streams: true,
    });
  });

  it("refuses a day that is not one", async () => {
    await expect(
      loader(
        loaderArgs(
          "/app/workspace/calendar/schedule/event-full-days/new?date=soon",
        ),
      ),
    ).rejects.toMatchObject({ status: 400 });
  });

  it("makes the event and opens it, keeping the query", async () => {
    await expectPost(action, {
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

    const result = await action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }),
    );

    expect(locationOf(result)).toMatch(/event-full-days\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.schedule.scheduleEventFullDaysCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
