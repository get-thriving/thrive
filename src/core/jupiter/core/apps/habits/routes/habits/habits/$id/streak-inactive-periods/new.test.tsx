// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { makeApiError, validationErrorBody } from "#/core/testing/api-error";
import { apiClient } from "#/core/testing/fake-api-client";
import { actionArgs } from "#/core/testing/route-args";
import { expectPost } from "#/core/testing/route-cases";
import { action } from "#/core/apps/habits/routes/habits/habits/$id/streak-inactive-periods/new";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH =
  "/app/workspace/apps/habits/habits/1/streak-inactive-periods/new?viewOneIncludeStreakMarksEarliestDate=2026-01-01";
const PARAMS = { id: "1" };
const FORM = { name: "Ill", startDate: "2026-06-01", endDate: "2026-06-07" };

describe("the new streak break page", () => {
  it("adds the break and goes back to the habit, at the days it showed", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: FORM,
      calls: "habits.habitStreakInactivePeriodCreate",
      with: {
        habit_ref_id: "1",
        name: "Ill",
        start_date: "2026-06-01",
        end_date: "2026-06-07",
      },
      to: "/app/workspace/apps/habits/habits/1?viewOneIncludeStreakMarksEarliestDate=2026-01-01",
    });
  });

  it("shows what the WebAPI refused", async () => {
    apiClient.habits.habitStreakInactivePeriodCreate.mockRejectedValue(
      makeApiError(422, validationErrorBody("end_date", "Before the start")),
    );

    expect(await action(actionArgs(PATH, FORM, PARAMS))).toMatchObject({
      theType: "some-error-no-data",
    });
  });
});
