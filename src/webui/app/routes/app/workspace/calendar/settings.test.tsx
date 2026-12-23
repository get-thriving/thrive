// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost, withSummaries } from "@jupiter/core/testing/route-cases";

import { action, loader } from "~/routes/app/workspace/calendar/settings";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/calendar/settings";

describe("the calendar settings", () => {
  it("loads the streams, the sync runs and the extra time zones", async () => {
    withSummaries([], { schedule_streams: [{ ref_id: "s" }] });
    apiClient.schedule.scheduleExternalSyncLoadRuns.mockResolvedValue({
      entries: [{ ref_id: "run" }],
    } as never);
    apiClient.calendar.calendarLoadSettings.mockResolvedValue({
      additional_timezones: ["Asia/Tokyo"],
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({
      scheduleStreams: [{ ref_id: "s" }],
      entries: [{ ref_id: "run" }],
      additionalTimezones: ["Asia/Tokyo"],
    });
  });

  it("loads no streams when the summaries leave them out", async () => {
    withSummaries([], {});
    apiClient.schedule.scheduleExternalSyncLoadRuns.mockResolvedValue({
      entries: [],
    } as never);
    apiClient.calendar.calendarLoadSettings.mockResolvedValue({
      additional_timezones: [],
    } as never);

    expect(await loader(loaderArgs(PATH))).toMatchObject({
      scheduleStreams: [],
    });
  });

  it("syncs the streams picked, and stays", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: {
          intent: "sync",
          scheduleStreamRefIds: "s1,s2",
          syncEvenIfNotModified: "on",
        },
        calls: "schedule.scheduleExternalSyncDo",
        with: {
          sync_even_if_not_modified: true,
          filter_schedule_stream_ref_id: ["s1", "s2"],
        },
        to: null,
      }),
    ).toEqual({ theType: "no-error-no-data" });
  });

  it("syncs every stream when none is picked", async () => {
    await expectPost(action, {
      path: PATH,
      form: { intent: "sync", scheduleStreamRefIds: "" },
      calls: "schedule.scheduleExternalSyncDo",
      with: {
        sync_even_if_not_modified: false,
        filter_schedule_stream_ref_id: undefined,
      },
      to: null,
    });
  });

  it.each([
    ["Asia/Tokyo,UTC", ["Asia/Tokyo", "UTC"]],
    ["", []],
  ])("sets the extra time zones to %j and reloads", async (zones, value) => {
    await expectPost(action, {
      path: PATH,
      form: { intent: "update-timezones", additionalTimezones: zones },
      calls: "calendar.calendarUpdateSettings",
      with: { additional_timezones: { should_change: true, value } },
      to: PATH,
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.calendar.calendarUpdateSettings.mockRejectedValue(
      makeApiError(
        422,
        validationErrorBody("additional_timezones", "Unknown zone"),
      ),
    );

    expect(
      await action(
        actionArgs(PATH, {
          intent: "update-timezones",
          additionalTimezones: "Mars",
        }),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
