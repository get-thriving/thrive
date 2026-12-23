// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { makeApiError } from "@jupiter/core/testing/api-error";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { actionArgs, loaderArgs } from "@jupiter/core/testing/route-args";
import { locationOf } from "@jupiter/core/testing/route-cases";

import {
  action,
  loader,
} from "~/routes/app/workspace/calendar/time-event/full-days-block/$id";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

const PATH =
  "/app/workspace/calendar/time-event/full-days-block/b?date=2026-06-15";
const PARAMS = { id: "b" };

describe("a full days block on the calendar", () => {
  it("loads the block and what it comes from", async () => {
    apiClient.timeEvents.timeEventFullDaysBlockLoad.mockResolvedValue({
      full_days_block: { ref_id: "b" },
      person: { ref_id: "p" },
      occasion: { ref_id: "o" },
    } as never);

    expect(await loader(loaderArgs(PATH, PARAMS))).toMatchObject({
      fullDaysBlock: { ref_id: "b" },
      person: { ref_id: "p" },
      occasion: { ref_id: "o" },
      vacation: undefined,
    });
    expect(
      apiClient.timeEvents.timeEventFullDaysBlockLoad,
    ).toHaveBeenCalledWith({
      ref_id: "b",
      allow_archived: true,
    });
  });

  it("is not found for a block that is not there", async () => {
    apiClient.timeEvents.timeEventFullDaysBlockLoad.mockRejectedValue(
      makeApiError(404),
    );

    await expect(loader(loaderArgs(PATH, PARAMS))).rejects.toMatchObject({
      status: 404,
    });
  });

  it("goes back to the calendar on any post", async () => {
    expect(locationOf(await action(actionArgs(PATH, {}, PARAMS)))).toBe(
      "/app/workspace/calendar?date=2026-06-15",
    );
  });
});
