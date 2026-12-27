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
  untilSettled,
} from "@jupiter/core/testing/route-page";
import {
  ARCHIVE_AND_REMOVE_INTENTS,
  expectPost,
  locationOf,
  noTagsOrContacts,
  publishPosts,
  withSummaries,
} from "@jupiter/core/testing/route-cases";
import { NamedEntityTag, ScheduleStreamSource } from "@jupiter/webapi-client";
import {
  aFullDaysEvent,
  aStream,
} from "@jupiter/core/apps/schedule/testing/schedule";
import { aFullDaysBlock } from "@jupiter/core/common/sub/time_events/testing/full-days-entry";
import { anAccessStatus } from "@jupiter/core/common/sub/access/testing/access-status";
import { aNote } from "@jupiter/core/common/sub/notes/testing/note";

import * as page from "~/routes/app/workspace/calendar/schedule/event-full-days/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH =
  "/app/workspace/calendar/schedule/event-full-days/e?date=2026-06-15&sourceStartDate=2026-06-14";
const PARAMS = { id: "e" };
const CALENDAR = "/app/workspace/calendar?date=2026-06-15";

function withEvent(streamRefId: string) {
  withSummaries([], { schedule_streams: [{ ref_id: "s1" }] });
  noTagsOrContacts();
  apiClient.schedule.scheduleEventFullDaysLoad.mockResolvedValue({
    schedule_stream: { ref_id: streamRefId },
    schedule_event_full_days: { ref_id: "e" },
    time_event_full_days_block: { ref_id: "b" },
    note: null,
    tags: [],
    owner: { ref_id: "ada" },
  } as never);
}

describe("the schedule event page's loader", () => {
  it("loads the event, its block and the streams it can move to", async () => {
    withEvent("s1");

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      allScheduleStreams: [{ ref_id: "s1" }],
      scheduleEventFullDays: { ref_id: "e" },
      timeEventFullDaysBlock: { ref_id: "b" },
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
    expect(apiClient.schedule.scheduleEventFullDaysLoad).toHaveBeenCalledWith({
      ref_id: "e",
      allow_archived: true,
    });
  });

  it("adds the event's own stream when it is not among the ones to pick", async () => {
    withEvent("s2");

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      allScheduleStreams: [{ ref_id: "s1" }, { ref_id: "s2" }],
    });
  });

  it("is not found for an event that is not there", async () => {
    withSummaries();
    noTagsOrContacts();
    apiClient.schedule.scheduleEventFullDaysLoad.mockRejectedValue(
      makeApiError(404),
    );

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });
});

describe("the schedule event page's action", () => {
  it.each([
    [
      { row: "name", name: "Holiday" },
      {
        name: { should_change: true, value: "Holiday" },
        start_date: { should_change: false },
        duration_days: { should_change: false },
      },
    ],
    [
      { row: "start-date", startDate: "2026-06-15" },
      {
        name: { should_change: false },
        start_date: { should_change: true, value: "2026-06-15" },
        duration_days: { should_change: false },
      },
    ],
    [
      { row: "duration", durationDays: "3" },
      {
        name: { should_change: false },
        start_date: { should_change: false },
        duration_days: { should_change: true, value: 3 },
      },
    ],
  ])("saves the row %o alone, and stays", async (row, changes) => {
    apiClient.schedule.scheduleEventFullDaysUpdate.mockResolvedValue(
      {} as never,
    );

    const result = await page.action(
      actionArgs(PATH, { intent: "row", ...row }, PARAMS),
    );

    expect(apiClient.schedule.scheduleEventFullDaysUpdate).toHaveBeenCalledWith(
      { ref_id: "e", ...changes },
    );
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("moves the event to another stream and stays on it", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "change-schedule-stream", scheduleStreamRefId: "s2" },
      calls: "schedule.scheduleEventFullDaysChangeScheduleStream",
      with: { ref_id: "e", schedule_stream_ref_id: "s2" },
      to: PATH,
    });
  });

  it("adds a note and stays on the event", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: {
        owner: `${NamedEntityTag.SCHEDULE_EVENT_FULL_DAYS}:std:e`,
        content: [],
      },
      to: PATH,
    });
  });

  it.each(ARCHIVE_AND_REMOVE_INTENTS)(
    "does %s and goes back to the calendar",
    async (intent, verb) => {
      await expectPost(page.action, {
        path: PATH,
        params: PARAMS,
        form: { intent },
        calls: `schedule.scheduleEventFullDays${verb}`,
        with: { ref_id: "e" },
        to: CALENDAR,
      });
    },
  );

  it("goes back to the time plan that opened it", async () => {
    apiClient.schedule.scheduleEventFullDaysArchive.mockResolvedValue(
      {} as never,
    );

    const result = await page.action(
      actionArgs(
        "/app/workspace/calendar/schedule/event-full-days/e?timePlanRefId=tp",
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
      await expectPost(page.action, post);
    },
  );

  it("says what the WebAPI refused about a row", async () => {
    apiClient.schedule.scheduleEventFullDaysUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("duration_days", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(
          PATH,
          { intent: "row", row: "duration", durationDays: "300" },
          PARAMS,
        ),
      ),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});

describe("the schedule event page, shown", () => {
  const PATTERN = "/app/workspace/calendar/schedule/event-full-days/:id";

  function show(data: Record<string, unknown> = {}, path = PATH) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path,
      pattern: PATTERN,
      loaderData: {
        scheduleEventFullDays: aFullDaysEvent("e"),
        timeEventFullDaysBlock: aFullDaysBlock(),
        allScheduleStreams: [aStream("1", "Personal"), aStream("w", "Work")],
        note: null,
        tags: [],
        contacts: [],
        location: null,
        allTags: [],
        allContacts: [],
        publishEntity: null,
        owner: { ref_id: "1" },
        accessStatus: anAccessStatus("ScheduleEventFullDays:std:e"),
        ...data,
      },
      action: posts.action,
    });
    return { posts, ...rendered };
  }

  it("saves the name of one's own event as a row, with no Save", async () => {
    const { posts, user } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toBeEnabled();
    await untilSettled();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    await user.clear(name);
    await user.type(name, "Holiday{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Holiday" });
  });

  it("saves a length picked as its row", async () => {
    const { posts, user } = show();

    await screen.findByRole("textbox", { name: "Name" });
    await untilSettled();
    await user.click(screen.getByRole("button", { name: "3d" }));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "duration", durationDays: "3" });
  });

  it("holds a name that is not there", async () => {
    const { posts, user } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    await untilSettled();
    await user.clear(name);
    await user.type(name, "{Enter}");

    expect(await screen.findByText(/An event needs a name/u)).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });

  it("adds a note when there is none", async () => {
    const { posts, user } = show();

    await untilSettled();
    await user.click(
      await screen.findByRole("button", { name: "Create Note" }),
    );

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create-note" });
  });

  it("shows the note there is, and offers no other", async () => {
    show({
      note: aNote({ owner: "ScheduleEventFullDays:std:e" as never }),
    });

    expect(
      await screen.findByRole("button", { name: "Create Note" }),
    ).toBeDisabled();
  });

  it.each([
    [
      "an archived event",
      { scheduleEventFullDays: aFullDaysEvent("e", { archived: true }) },
    ],
    ["an event one may only read", { accessStatus: null }],
  ])("only shows %s", async (_, data) => {
    show(data);

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  it("does not let one rename an event from an outside calendar", async () => {
    show({
      scheduleEventFullDays: aFullDaysEvent("e", {
        source: ScheduleStreamSource.EXTERNAL_ICAL,
      }),
    });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find event full days with ID e!",
    error:
      "There was an error loading event full days with ID e! Please try again!",
  });
});
