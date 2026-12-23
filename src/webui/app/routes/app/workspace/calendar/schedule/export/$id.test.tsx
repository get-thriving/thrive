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
  noTagsOrContacts,
} from "@jupiter/core/testing/route-cases";
import { NamedEntityTag } from "@jupiter/webapi-client";

import {
  action,
  loader,
} from "~/routes/app/workspace/calendar/schedule/export/$id";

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

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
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

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it.each([
    ["s1,s2", ["s1", "s2"]],
    ["", []],
  ])(
    "saves the export with streams %j and goes back to the list",
    async (streams, ids) => {
      await expectPost(action, {
        path: PATH,
        params: PARAMS,
        form: { intent: "update", name: "Work", scheduleStreamRefIds: streams },
        calls: "schedule.scheduleExportUpdate",
        with: {
          ref_id: "x",
          name: { should_change: true, value: "Work" },
          schedule_stream_ref_ids: { should_change: true, value: ids },
        },
        to: LIST,
      });
    },
  );

  it("adds a note and stays on the export", async () => {
    await expectPost(action, {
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
      await expectPost(action, {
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
      await action(actionArgs(PATH, { intent: "archive" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
