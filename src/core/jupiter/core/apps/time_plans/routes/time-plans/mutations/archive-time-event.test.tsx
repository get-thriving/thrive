// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action } from "#/core/apps/time_plans/routes/time-plans/mutations/archive-time-event";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/mutations/archive-time-event";

describe("archiving a time event from a time plan", () => {
  it("archives the block and gives it back", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: { timeEventRefId: "9" },
        calls: "timeEvents.timeEventInDayBlockArchive",
        with: { ref_id: "9" },
        returns: { archived_time_event_in_day_block: { ref_id: "9" } },
        to: null,
      }),
    ).toEqual({
      theType: "no-error-some-data",
      data: { archived_time_event_in_day_block: { ref_id: "9" } },
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.timeEvents.timeEventInDayBlockArchive.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Not allowed")),
    );

    expect(
      await action(actionArgs(PATH, { timeEventRefId: "9" })),
    ).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
