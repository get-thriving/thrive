// @vitest-environment node
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";

import { loader } from "~/routes/app/workspace/gamification";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the scores page", () => {
  it("loads the scores and their history", async () => {
    apiClient.users.userLoad.mockResolvedValue({
      user_score_overview: { daily_score: 3 },
      user_score_history: { weekly_scores: [] },
    } as never);

    expect(await loader(loaderArgs("/app/workspace/gamification"))).toEqual({
      userScoreOverview: { daily_score: 3 },
      userScoreHistory: { weekly_scores: [] },
    });
  });
});
