// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import {
  makeApiError,
  validationErrorBody,
} from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { expectPost, locationOf } from "@jupiter/core/testing/route-cases";
import { CREATE_AND_ANOTHER_INTENT } from "@jupiter/core/infra/create-and-another";

import {
  action,
  loader,
} from "~/routes/app/workspace/calendar/schedule/export/new";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/calendar/schedule/export/new?date=2026-06-15";
const FORM = { name: "Work", scheduleStreamRefIds: "s1,s2" };

describe("the new schedule export page", () => {
  it("loads the streams one can export", async () => {
    apiClient.schedule.scheduleStreamFind.mockResolvedValue({
      entries: [{ schedule_stream: { ref_id: "s" } }],
    } as never);

    expect(await loader(loaderArgs(PATH))).toEqual({
      allScheduleStreams: [{ ref_id: "s" }],
    });
  });

  it("makes the export and opens it, keeping the query", async () => {
    await expectPost(action, {
      path: PATH,
      form: FORM,
      calls: "schedule.scheduleExportCreate",
      with: { name: "Work", schedule_stream_ref_ids: ["s1", "s2"] },
      returns: { new_schedule_export: { ref_id: "x" } },
      to: "/app/workspace/calendar/schedule/export/x?date=2026-06-15",
    });
  });

  it("makes an export of no streams", async () => {
    await expectPost(action, {
      path: PATH,
      form: { name: "Work", scheduleStreamRefIds: "" },
      calls: "schedule.scheduleExportCreate",
      with: { name: "Work", schedule_stream_ref_ids: [] },
      returns: { new_schedule_export: { ref_id: "x" } },
      to: "/app/workspace/calendar/schedule/export/x?date=2026-06-15",
    });
  });

  it("comes back to make another", async () => {
    apiClient.schedule.scheduleExportCreate.mockResolvedValue({
      new_schedule_export: { ref_id: "x" },
    } as never);

    const result = await action(
      actionArgs(PATH, { intent: CREATE_AND_ANOTHER_INTENT, ...FORM }),
    );

    expect(locationOf(result)).toMatch(/export\/new\?/u);
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.schedule.scheduleExportCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(await action(actionArgs(PATH, FORM))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
