import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import {
  aFullDaysEvent,
  aStream,
} from "@jupiter/core/apps/schedule/testing/schedule";
import { aFullDaysBlock } from "@jupiter/core/common/sub/time_events/testing/full-days-entry";
import { NamedEntityTag } from "@jupiter/webapi-client";

import { itIsAPublishedPage } from "~/testing/published-page";
import * as page from "~/routes/publish/schedule-stream/$externalId/full-days-event/$eventId";

const { loader } = page;

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const URL_PATH = "/publish/ext/ev";
const PARAMS = { externalId: "ext", eventId: "ev" };

describe("the published page of a schedule event full days", () => {
  it("loads what was shared", async () => {
    apiClient.schedule.scheduleEventFullDaysLoadPublicFromScheduleStream.mockResolvedValue(
      {
        contacts: { k: "contacts" },
        location: { k: "location" },
        note: { k: "note" },
        schedule_event_full_days: {
          k: "schedule_event_full_days",
          name: "Shared",
          last_modified_time: "2026-06-15T09:00:00Z",
        },
        schedule_stream: { k: "schedule_stream" },
        tags: { k: "tags" },
        time_event_full_days_block: { k: "time_event_full_days_block" },
      } as never,
    );

    const result = await loader(loaderArgs(URL_PATH, PARAMS));

    expect(
      apiClient.schedule.scheduleEventFullDaysLoadPublicFromScheduleStream,
    ).toHaveBeenCalledWith({ external_id: "ext", ref_id: "ev" });
    expect(result).toMatchObject({
      contacts: { k: "contacts" },
      externalId: "ext",
      location: { k: "location" },
      note: { k: "note" },
      scheduleEventFullDays: {
        k: "schedule_event_full_days",
        name: "Shared",
        last_modified_time: "2026-06-15T09:00:00Z",
      },
      scheduleStream: { k: "schedule_stream" },
      tags: { k: "tags" },
      timeEventFullDaysBlock: { k: "time_event_full_days_block" },
    });
    expect(result?.pageMeta).toMatchObject({
      name: "Shared",
      canonicalUrl: expect.stringContaining(URL_PATH),
    });
  });

  it("fills in what the owner did not share", async () => {
    apiClient.schedule.scheduleEventFullDaysLoadPublicFromScheduleStream.mockResolvedValue(
      {
        schedule_event_full_days: {
          k: "schedule_event_full_days",
          name: "Shared",
          last_modified_time: "2026-06-15T09:00:00Z",
        },
        schedule_stream: { k: "schedule_stream" },
        time_event_full_days_block: { k: "time_event_full_days_block" },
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
    apiClient.schedule.scheduleEventFullDaysLoadPublicFromScheduleStream.mockRejectedValue(
      makeApiError(404),
    );

    await expect(loader(loaderArgs(URL_PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the published page of a full-days event in its stream, shown", () => {
  itIsAPublishedPage(page, {
    path: "/publish/ext/ev",
    pattern: "/publish/:externalId/:eventId",
    entityType: NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS,
    loaderData: {
      externalId: "ext",
      scheduleEventFullDays: aFullDaysEvent("ev"),
      timeEventFullDaysBlock: aFullDaysBlock(),
      scheduleStream: aStream("2", "Work"),
      note: null,
      tags: [],
      contacts: [],
      location: null,
    },
    shows: "Conference",
    notFound: "Could not find full-days event ev in published stream ext!",
    error: "There was an error loading full-days event ev! Please try again!",
  });
});
