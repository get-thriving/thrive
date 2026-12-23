// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import {
  ARCHIVE_AND_REMOVE_INTENTS,
  expectPost,
  locationOf,
  noTagsOrContacts,
  publishPosts,
  withSummaries,
} from "@jupiter/core/testing/route-cases";
import { NamedEntityTag } from "@jupiter/webapi-client";

import {
  action,
  loader,
} from "~/routes/app/workspace/calendar/schedule/event-in-day/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH =
  "/app/workspace/calendar/schedule/event-in-day/e?date=2026-06-15&sourceStartDate=2026-06-14";
const PARAMS = { id: "e" };
const CALENDAR = "/app/workspace/calendar?date=2026-06-15";

function withEvent(streamRefId: string) {
  withSummaries([], { schedule_streams: [{ ref_id: "s1" }] });
  noTagsOrContacts();
  apiClient.schedule.scheduleEventInDayLoad.mockResolvedValue({
    schedule_stream: { ref_id: streamRefId },
    schedule_event_in_day: { ref_id: "e" },
    time_event_in_day_block: { ref_id: "b" },
    note: null,
    tags: [],
    owner: { ref_id: "ada" },
  } as never);
}

describe("the schedule event page's loader", () => {
  it("loads the event, its block and the streams it can move to", async () => {
    withEvent("s1");

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
      allScheduleStreams: [{ ref_id: "s1" }],
      scheduleEventInDay: { ref_id: "e" },
      timeEventInDayBlock: { ref_id: "b" },
      note: null,
      tags: [],
      contacts: [],
      location: null,
      allTags: [],
      allContacts: [],
      publishEntity: null,
      owner: { ref_id: "ada" },
      accessStatus: null,
    });
    expect(apiClient.schedule.scheduleEventInDayLoad).toHaveBeenCalledWith({
      ref_id: "e",
      allow_archived: true,
    });
  });

  it("adds the event's own stream when it is not among the ones to pick", async () => {
    withEvent("s2");

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      allScheduleStreams: [{ ref_id: "s1" }, { ref_id: "s2" }],
    });
  });

  it("is not found for an event that is not there", async () => {
    withSummaries();
    noTagsOrContacts();
    apiClient.schedule.scheduleEventInDayLoad.mockRejectedValue(
      makeApiError(404),
    );

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the schedule event page's action", () => {
  it("saves the event and goes back to the calendar", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "update",
        userTimezone: "Europe/Bucharest",
        name: "Gym",
        startDate: "2026-06-15",
        startTimeInDay: "10:00",
        durationMins: "60",
        bufferBeforeMins: "",
        bufferAfterMins: "5",
      },
      calls: "schedule.scheduleEventInDayUpdate",
      with: {
        ref_id: "e",
        name: { should_change: true, value: "Gym" },
        start_date: { should_change: true, value: "2026-06-15" },
        start_time_in_day: { should_change: true, value: "07:00" },
        duration_mins: { should_change: true, value: 60 },
        buffer_before_mins: { should_change: true, value: null },
        buffer_after_mins: { should_change: true, value: 5 },
      },
      to: CALENDAR,
    });
  });

  it("moves the event to another stream and stays on it", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "change-schedule-stream", scheduleStreamRefId: "s2" },
      calls: "schedule.scheduleEventInDayChangeScheduleStream",
      with: { ref_id: "e", schedule_stream_ref_id: "s2" },
      to: PATH,
    });
  });

  it("adds a note and stays on the event", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: {
        owner: `${NamedEntityTag.SCHEDULE_EVENT_IN_DAY}:std:e`,
        content: [],
      },
      to: PATH,
    });
  });

  it.each(ARCHIVE_AND_REMOVE_INTENTS)(
    "does %s and goes back to the calendar",
    async (intent, verb) => {
      await expectPost(action, {
        path: PATH,
        params: PARAMS,
        form: { intent },
        calls: `schedule.scheduleEventInDay${verb}`,
        with: { ref_id: "e" },
        to: CALENDAR,
      });
    },
  );

  it("goes back to the time plan that opened it", async () => {
    apiClient.schedule.scheduleEventInDayArchive.mockResolvedValue({} as never);

    const result = await action(
      actionArgs(
        "/app/workspace/calendar/schedule/event-in-day/e?timePlanRefId=tp",
        { intent: "archive" },
        PARAMS,
      ),
    );

    expect(locationOf(result)).toMatch(
      /^\/app\/workspace\/apps\/time-plans\/tp\b/u,
    );
  });

  it.each(publishPosts(PATH, PARAMS))(
    "does %s and stays on the event",
    async (_, post) => {
      await expectPost(action, post);
    },
  );

  it("shows what the WebAPI refused", async () => {
    apiClient.schedule.scheduleEventInDayUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await action(
        actionArgs(
          PATH,
          {
            intent: "update",
            userTimezone: "Europe/Bucharest",
            name: "Gym",
            startDate: "2026-06-15",
            startTimeInDay: "10:00",
            durationMins: "60",
            bufferBeforeMins: "",
            bufferAfterMins: "5",
          },
          PARAMS,
        ),
      ),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
