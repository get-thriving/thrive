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
  noTagsOrContacts,
} from "@jupiter/core/testing/route-cases";
import { NamedEntityTag } from "@jupiter/webapi-client";
import {
  anExport,
  aStream,
} from "@jupiter/core/apps/schedule/testing/schedule";
import { aTag } from "@jupiter/core/common/sub/tags/testing/tag";
import { aNote } from "@jupiter/core/common/sub/notes/testing/note";

import * as page from "~/routes/app/workspace/calendar/schedule/export/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/calendar/schedule/export/x?date=2026-06-15";
const PARAMS = { id: "x" };
const LIST = "/app/workspace/calendar/schedule/export?date=2026-06-15";

describe("the schedule export page", () => {
  it("loads the export, its note and tags, and the streams", async () => {
    apiClient.schedule.scheduleExportLoad.mockResolvedValue({
      schedule_export: { ref_id: "x" },
      note: { ref_id: "n" },
      tags: [{ ref_id: "t" }],
    } as never);
    apiClient.tags.tagFind.mockResolvedValue({
      tags: [{ ref_id: "t2" }],
    } as never);
    apiClient.schedule.scheduleStreamFind.mockResolvedValue({
      entries: [{ schedule_stream: { ref_id: "s" } }],
    } as never);

    expect(await page.loader(loaderArgs(PATH, PARAMS))).toEqual({
      scheduleExport: { ref_id: "x" },
      note: { ref_id: "n" },
      tags: [{ ref_id: "t" }],
      allTags: [{ ref_id: "t2" }],
      allScheduleStreams: [{ ref_id: "s" }],
    });
    expect(apiClient.schedule.scheduleExportLoad).toHaveBeenCalledWith({
      ref_id: "x",
      allow_archived: true,
    });
  });

  it("is not found for an export that is not there", async () => {
    apiClient.schedule.scheduleExportLoad.mockRejectedValue(makeApiError(404));
    noTagsOrContacts();
    apiClient.schedule.scheduleStreamFind.mockResolvedValue({
      entries: [],
    } as never);

    await expect(page.loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    [
      { row: "name", name: "Work" },
      {
        name: { should_change: true, value: "Work" },
        schedule_stream_ref_ids: { should_change: false },
      },
    ],
    [
      { row: "streams", scheduleStreamRefIds: "s1,s2" },
      {
        name: { should_change: false },
        schedule_stream_ref_ids: { should_change: true, value: ["s1", "s2"] },
      },
    ],
    [
      { row: "streams", scheduleStreamRefIds: "" },
      {
        name: { should_change: false },
        schedule_stream_ref_ids: { should_change: true, value: [] },
      },
    ],
  ])("saves the row %o alone, and stays", async (row, changes) => {
    apiClient.schedule.scheduleExportUpdate.mockResolvedValue({} as never);

    const result = await page.action(
      actionArgs(PATH, { intent: "row", ...row }, PARAMS),
    );

    expect(apiClient.schedule.scheduleExportUpdate).toHaveBeenCalledWith({
      ref_id: "x",
      ...changes,
    });
    expect(result).toEqual({ theType: "no-error-no-data" });
  });

  it("says what the WebAPI refused about a row", async () => {
    apiClient.schedule.scheduleExportUpdate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await page.action(
        actionArgs(PATH, { intent: "row", row: "name", name: "Work" }, PARAMS),
      ),
    ).toMatchObject({ theType: "some-error-no-data" });
  });

  it("adds a note and stays on the export", async () => {
    await expectPost(page.action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: `${NamedEntityTag.SCHEDULE_EXPORT}:std:x`, content: [] },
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
        calls: `schedule.scheduleExport${verb}`,
        with: { ref_id: "x" },
        to: LIST,
      });
    },
  );

  it("shows what the WebAPI refused", async () => {
    apiClient.schedule.scheduleExportArchive.mockRejectedValue(
      makeApiError(409, validationErrorBody("body", "Already archived")),
    );

    expect(
      await page.action(actionArgs(PATH, { intent: "archive" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});

describe("the schedule export page, shown", () => {
  const PATTERN = "/app/workspace/calendar/schedule/export/:id";

  function show(data: Record<string, unknown> = {}, phone = false) {
    const posts = recordPosts();
    const rendered = renderRoute(page, {
      path: PATH,
      pattern: PATTERN,
      loaderData: {
        scheduleExport: anExport("x"),
        note: null,
        tags: [],
        allTags: [],
        allScheduleStreams: [aStream("1", "Personal"), aStream("2", "Work")],
        ...data,
      },
      action: posts.action,
      phone,
    });
    return { posts, ...rendered };
  }

  it("saves the export's name as a row, with no Save", async () => {
    const { posts, user } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    expect(name).toHaveValue("Work calendar");
    expect(screen.queryByRole("button", { name: "Save" })).toBeNull();
    await user.clear(name);
    await user.type(name, "Office{Enter}");

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "name", name: "Office" });
  });

  it("saves the streams picked as their row", async () => {
    const { posts, user } = show();

    await user.click(
      await screen.findByRole("combobox", { name: "Calendar Streams" }),
    );
    await user.click(screen.getByRole("option", { name: "Work" }));

    await expect
      .poll(() => posts.last())
      .toEqual({ intent: "row", row: "streams", scheduleStreamRefIds: "1" });
  });

  it("holds a name that is not there", async () => {
    const { posts, user } = show();

    const name = await screen.findByRole("textbox", { name: "Name" });
    await user.clear(name);
    await user.type(name, "{Enter}");

    expect(await screen.findByText(/An export needs a name/u)).toBeTruthy();
    expect(posts.all).toHaveLength(0);
  });

  it("gives the link to read the export from, and copies it", async () => {
    const { user } = show();
    const url = "FAKE-FAKE/app/public/schedule/export/f00d";
    expect(await screen.findByDisplayValue(url)).toBeTruthy();
    const writeText = vi.spyOn(navigator.clipboard, "writeText");

    await user.click(screen.getByRole("button", { name: "Copy" }));

    expect(writeText).toHaveBeenCalledWith(url);
    expect(
      await screen.findByRole("button", { name: "Copied" }),
    ).toBeDisabled();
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
    show({ note: aNote({ owner: "ScheduleExport:std:x" as never }) });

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

  it("only shows an archived export", async () => {
    show({ scheduleExport: anExport("x", { archived: true }) });

    expect(await screen.findByRole("textbox", { name: "Name" })).toBeDisabled();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    pattern: PATTERN,
    notFound: "Could not find export #x!",
    error: "There was an error loading export #x! Please try again!",
  });
});
