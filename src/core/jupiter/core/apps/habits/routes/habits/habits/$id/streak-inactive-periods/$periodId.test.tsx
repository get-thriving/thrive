// @vitest-environment node
import { describe, it, vi } from "vitest";

import { expectPost } from "#/core/testing/route-cases";
import { action } from "#/core/apps/habits/routes/habits/habits/$id/streak-inactive-periods/$periodId";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

const PATH = "/app/workspace/apps/habits/habits/1/streak-inactive-periods/p1";
const PARAMS = { id: "1", periodId: "p1" };
const HABIT = "/app/workspace/apps/habits/habits/1";

describe("the streak break page", () => {
  it("saves the break and goes back to the habit", async () => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: {
        intent: "update",
        name: "Ill",
        startDate: "2026-06-01",
        endDate: "2026-06-08",
      },
      calls: "habits.habitStreakInactivePeriodUpdate",
      with: {
        ref_id: "p1",
        name: "Ill",
        start_date: "2026-06-01",
        end_date: "2026-06-08",
      },
      to: HABIT,
    });
  });

  it.each([
    ["archive", "habitStreakInactivePeriodArchive"],
    ["remove", "habitStreakInactivePeriodRemove"],
  ])("does %s", async (intent, method) => {
    await expectPost(action, {
      path: PATH,
      params: PARAMS,
      form: { intent },
      calls: `habits.${method}`,
      with: { ref_id: "p1" },
      to: HABIT,
    });
  });
});
