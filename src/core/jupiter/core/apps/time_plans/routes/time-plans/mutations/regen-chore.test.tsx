// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action } from "#/core/apps/time_plans/routes/time-plans/mutations/regen-chore";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/time-plans/mutations/regen-chore";

describe("making the tasks of a chore again from a time plan", () => {
  it("makes the chore's tasks again", async () => {
    expect(
      await expectPost(action, {
        path: PATH,
        form: { refId: "4" },
        calls: "chores.choreRegen",
        with: { ref_id: "4" },
        to: null,
      }),
    ).toEqual({ theType: "no-error-no-data" });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.chores.choreRegen.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Not allowed")),
    );

    expect(await action(actionArgs(PATH, { refId: "4" }))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
