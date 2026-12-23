// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action } from "#/core/apps/habits/routes/habits/habits/$id/streak-inactive-periods/reset";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH =
  "/app/workspace/apps/habits/habits/1/streak-inactive-periods/reset";
const PARAMS = { id: "1" };

describe("the page that resets a habit's streak", () => {
  it("resets the streak and goes back to the habit", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { name: "Fresh start" },
      calls: "habits.habitStreakInactivePeriodReset",
      with: { habit_ref_id: "1", name: "Fresh start" },
      to: "/app/workspace/apps/habits/habits/1",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.habits.habitStreakInactivePeriodReset.mockRejectedValue(
      makeApiError(422, validationErrorBody("name", "Too long")),
    );

    expect(
      await action(actionArgs(PATH, { name: "Fresh start" }, PARAMS)),
    ).toMatchObject({ theType: "some-error-no-data" });
  });
});
