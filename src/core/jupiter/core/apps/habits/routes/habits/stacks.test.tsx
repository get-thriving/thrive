// @vitest-environment node
import { describe, expect, it, vi } from "vitest";

import { apiClient } from "#/core/testing/fake-api-client";
import { loaderArgs } from "#/core/testing/route-args";
import { loader } from "#/core/apps/habits/routes/habits/stacks";

vi.mock(
  "#/core/infra/api-clients.server",
  () => import("#/core/testing/fake-api-clients-server"),
);

describe("the habit stacks page", () => {
  it("loads the stacks", async () => {
    apiClient.habits.habitStackFind.mockResolvedValue({
      entries: [{ habit_stack: { ref_id: "s1" } }],
    } as never);

    expect(
      await loader(loaderArgs("/app/workspace/apps/habits/stacks")),
    ).toEqual({ entries: [{ habit_stack: { ref_id: "s1" } }] });
  });
});
