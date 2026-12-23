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
  publishPosts,
} from "@jupiter/core/testing/route-cases";
import { NamedEntityTag, ScheduleStreamColor } from "@jupiter/webapi-client";

import {
  action,
  loader,
} from "~/routes/app/workspace/calendar/schedule/stream/$id";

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

    expect(await loader(loaderArgs(PATH, PARAMS))).toEqual({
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

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("saves the stream and goes back to the list", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "update", name: "Gym", color: ScheduleStreamColor.RED },
      calls: "schedule.scheduleStreamUpdate",
      with: {
        ref_id: "s",
        name: { should_change: true, value: "Gym" },
        color: { should_change: true, value: ScheduleStreamColor.RED },
      },
      to: LIST,
    });
  });

  it("adds a note and stays on the stream", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent: "create-note" },
      calls: "notes.noteCreate",
      with: { owner: `${NamedEntityTag.SCHEDULE_STREAM}:std:s`, content: [] },
      to: PATH,
    });
  });

  it("syncs the stream from its calendar now, and stays on it", async () => {
    await expectPost(action, {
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
      await expectPost(action, {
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
      await expectPost(action, post);
    },
  );

  it("shows what the WebAPI refused", async () => {
    apiClient.schedule.scheduleExternalSyncDo.mockRejectedValue(
      makeApiError(422, validationErrorBody("body", "Not an outside calendar")),
    );

    expect(
      await action(actionArgs(PATH, { intent: "sync" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
