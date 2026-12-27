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
  ARCHIVE_AND_REMOVE_INTENTS,
  expectPost,
  publishPosts,
} from "@jupiter/core/testing/route-cases";
import {
  NamedEntityTag,
  ScheduleStreamColor,
  ScheduleStreamSource,
} from "@jupiter/webapi-client";
import { aStream } from "@jupiter/core/apps/schedule/testing/schedule";
import { anAccessStatus } from "@jupiter/core/common/sub/access/testing/access-status";
import { aNote } from "@jupiter/core/common/sub/notes/testing/note";
import { aTag } from "@jupiter/core/common/sub/tags/testing/tag";

import * as page from "~/routes/app/workspace/calendar/schedule/stream/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/calendar/schedule/stream/s?date=2026-06-15";
const PARAMS = { id: "s" };
const LIST = "/app/workspace/calendar/schedule/stream?date=2026-06-15";

describe("the schedule stream page", () => {
  it("loads the stream, its note, tags, owner and publishing", async () => {
    apiClient.schedule.scheduleStreamLoad.mockResolvedValue({
      schedule_stream: { ref_id: "s" },
      note: { ref_id: "n" },
      tags: [{ ref_id: "t" }],
      owner: { ref_id: "ada" },
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({
      tags: [{ ref_id: "t2" }],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      scheduleStream: { ref_id: "s" },
      note: { ref_id: "n" },
      tags: [{ ref_id: "t" }],
      allTags: [{ ref_id: "t2" }],
      publishEntity: null,
      owner: { ref_id: "ada" },
      accessStatus: null,
    });
  });

  it("is not found for a stream that is not there", async () => {
    apiClient.schedule.scheduleStreamLoad.mockRejectedValue(makeApiError(404));

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    [
      { row: "name", name: "Gym" },
      {
        name: { should_change: true, value: "Gym" },
        color: { should_change: false },
      },
    ],
    [
      { row: "color", color: ScheduleStreamColor.RED },
      {
        name: { should_change: false },
        color: { should_change: true, value: ScheduleStreamColor.RED },
      },
    ],
  ])("saves the row %o alone, and stays", async (row, changes) => {
    apiClient.schedule.scheduleStreamUpdate.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "row", ...row }, PARAMS),
    );

    expect(apiClient.schedule.scheduleStreamUpdate).toHaveBeenCalledWith({
      ref_id: "s",
      ...changes,
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.schedule.scheduleStreamUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "Gym" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  it("adds a note and stays on the stream", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: `${NamedEntityTag.SCHEDULE_STREAM}:std:s`, content: [] },
      to: PATH,
    });
  });

  it("syncs the stream from its calendar now, and stays on it", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "sync" },
      calls: "schedule.scheduleExternalSyncDo",
      with: {
        sync_even_if_not_modified: true,
        filter_schedule_stream_ref_id: ["s"],
      },
      to: PATH,
    });
  });

  it.each(ARCHIVE_AND_REMOVE_INTENTS)(
    "does %s and goes back to the list",
    async (intent, verb) => {
      await expectPost(page.action, {
        path: PATH,
        params: PARAMS,
        form: { intent },
        calls: `schedule.scheduleStream${verb}`,
        with: { ref_id: "s" },
        to: LIST,
      });
    },
  );

  it.each(publishPosts(PATH, PARAMS))(
    "does %s and stays on the stream",
    async (_, post) => {
      await expectPost(page.action, post);
    },
  );

  it("shows what the WebAPI refused", async () => {
    apiClient.schedule.scheduleExternalSyncDo.mockRejectedValue(
      makeApiError(422, validationErrorBody("body", "Not an outside calendar")),
    );

    expect(
      await page.action(actionArgs(PATH, { intent: "sync" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the schedule stream page, shown", () => {
  const PATTERN = "/app/workspace/calendar/schedule/stream/:id";
  const STREAM = { ...aStream("s", "Personal"), archived: false };
  const EXTERNAL = {
    ...STREAM,
    name: "Office",
    source: ScheduleStreamSource.EXTERNAL_ICAL,
    source_ical_url: "https://calendar.example/work.ics",
  };

  function show(data: Record<string, unknown> = {}, phone = false) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        scheduleStream: STREAM,
        note: null,
        tags: [],
        allTags: [],
        publishEntity: null,
        owner: { ref_id: "1" },
        accessStatus: anAccessStatus("ScheduleStream:std:s"),
        ...data,
      },
      action: posts.action,
      phone,
    });
    return { posts, ...rendered };
  }

  it("saves the name of one's own stream as a row, with no Save", async () => {
    const { posts, user } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveValue("Personal");
    expect(name).toBeEnabled();
    expect(screen.getByRole("button", { name: "Sync" })).toBeDisabled();
    expect(screen.queryByDisplayValue(/calendar.example/u)).toBeNull();
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    await user.clear(name);
    await user.type(name, "Gym{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Gym" });
  });

  it("saves the color picked as its row", async () => {
    const { posts, user } = show();

    await user.click(await screen.findByRole("combobox", { name: "Color" }));
    await user.click(screen.getByRole("option", { name: "Red" }));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "color", color: ScheduleStreamColor.RED });
  });

  it("holds a name that is not there", async () => {
    const { posts, user } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "{Enter}");

    expect(await screen.findByText(/A stream needs a name/u)).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });

  it("syncs a stream read from an outside calendar, which it names", async () => {
    const { posts, user } = show({ scheduleStream: EXTERNAL });

    expect(
      await screen.findByDisplayValue("https://calendar.example/work.ics"),
    ).toBeTruthy();
    expect(screen.getByRole("textbox", { name: "Name" })).toBeDisabled();
    await user.click(screen.getByRole("button", { name: "Sync" }));

    await expect.poll(() => posts.last()).toMatchObject({ intent: "sync" });
  });

  it("adds a note when there is none", async () => {
    const { posts, user } = show();

    await user.click(
      await screen.findByRole("button", { name: "Create Note" }),
    );

    await expect
      .poll(() => posts.last())
      .toMatchObject({ intent: "create-note" });
  });

  it("shows the note there is, and offers no other", async () => {
    show({ note: aNote({ owner: "ScheduleStream:std:s" as never }) });

    expect(
      await screen.findByRole("button", { name: "Create Note" }),
    ).toBeDisabled();
  });

  it("shows its tags, one under another on a phone", async () => {
    show(
      { tags: [aTag("t1", "Office")], allTags: [aTag("t1", "Office")] },
      true,
    );

    expect(await screen.findAllByText("Office")).not.toHaveLength(0);
  });

  it.each([
    ["an archived stream", { scheduleStream: { ...STREAM, archived: true } }],
    ["a stream one may only read", { accessStatus: null }],
  ])("only shows %s", async (_, data) => {
    show(data);

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find stream #s!",
    error: "There was an error loading stream #s! Please try again!",
  });
});
