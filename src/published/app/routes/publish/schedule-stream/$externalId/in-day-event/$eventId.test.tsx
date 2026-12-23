// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/publish/schedule-stream/$externalId/in-day-event/$eventId";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const URL_PATH = "/publish/ext/ev";
const PARAMS = { externalId: "ext", eventId: "ev" };

describe("the published page of a schedule event in day", () => {
  it("loads what was shared", async () => {
    apiClient.schedule.scheduleEventInDayLoadPublicFromScheduleStream.mockResolvedValue(
      {
        contacts: { k: "contacts" },
        location: { k: "location" },
        note: { k: "note" },
        schedule_event_in_day: {
          k: "schedule_event_in_day",
          name: "Shared",
          last_modified_time: "2026-06-15T09:00:00Z",
        },
        schedule_stream: { k: "schedule_stream" },
        tags: { k: "tags" },
        time_event_in_day_block: { k: "time_event_in_day_block" },
      } as never,
    );

    const result = await loader(loaderArgs(URL_PATH, PARAMS));

    expect(
      apiClient.schedule.scheduleEventInDayLoadPublicFromScheduleStream,
    ).toHaveBeenCalledWith({ external_id: "ext", ref_id: "ev" });
    expect(result).toMatchObject({
      contacts: { k: "contacts" },
      externalId: "ext",
      location: { k: "location" },
      note: { k: "note" },
      scheduleEventInDay: {
        k: "schedule_event_in_day",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      scheduleStream: { k: "schedule_stream" },
      tags: { k: "tags" },
      timeEventInDayBlock: { k: "time_event_in_day_block" },
    });
    expect(result?.pageMeta).toMatchObject({
      name: "Shared",
      canonicalUrl: expect.stringContaining(URL_PATH),
    });
  });

  it("fills in what the owner did not share", async () => {
    apiClient.schedule.scheduleEventInDayLoadPublicFromScheduleStream.mockResolvedValue(
      {
        schedule_event_in_day: {
          k: "schedule_event_in_day",
          name: "Shared",
          last_modified_time: "2026-06-15T09:00:00Z",
        },
        schedule_stream: { k: "schedule_stream" },
        time_event_in_day_block: { k: "time_event_in_day_block" },
      } as never,
    );

    expect(await loader(loaderArgs(URL_PATH, PARAMS))).toMatchObject({
      contacts: [],
      location: null,
      note: null,
      tags: [],
    });
  });

  it("is not found when nothing is shared there", async () => {
    apiClient.schedule.scheduleEventInDayLoadPublicFromScheduleStream.mockRejectedValue(
      makeApiError(404),
    );

    await expect(loader(loaderArgs(URL_PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});
