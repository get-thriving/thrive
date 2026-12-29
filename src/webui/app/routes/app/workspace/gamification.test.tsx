import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { apiClient } from "@jupiter/core/testing/fake-api-client";
import { loaderArgs } from "@jupiter/core/testing/route-args";
import { renderRoute } from "@jupiter/core/testing/render";
import {
  itExplainsLoadErrors,
  untilSettled,
} from "@jupiter/core/testing/route-page";
import {
  aScoreOverview,
  scoresAt,
} from "@jupiter/core/gamification/testing/score";
import {
  aStreakHistory,
  aStreakOverview,
} from "@jupiter/core/gamification/testing/streak";

import * as page from "~/routes/app/workspace/gamification";

vi.mock(
  "@jupiter/core/infra/api-clients.server",
  () => import("@jupiter/core/testing/fake-api-clients-server"),
);

describe("the scores page", () => {
  it("loads the scores and their history", async () => {
    apiClient.users.userLoad.mockResolvedValue({
      user_score_overview: { daily_score: 3 },
      user_score_history: { weekly_scores: [] },
      user_streak_overview: { today: "2026-06-15" },
      user_streak_history: { days: [] },
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/gamification")),
    ).toEqual({
      userScoreOverview: { daily_score: 3 },
      userScoreHistory: { weekly_scores: [] },
      userStreakOverview: { today: "2026-06-15" },
      userStreakHistory: { days: [] },
    });
  });
});

describe("the scores page, shown", () => {
  const PATH = "/app/workspace/gamification";

  it("shows the streaks, the scores and how they went", async () => {
    renderRoute(page, {
      path: PATH,
      loaderData: {
        userScoreOverview: aScoreOverview(),
        userScoreHistory: {
          daily_scores: scoresAt("2026-06-13", "2026-06-14", "2026-06-15"),
          weekly_scores: [],
          monthly_scores: [],
          quarterly_scores: [],
        },
        userStreakOverview: aStreakOverview(),
        userStreakHistory: aStreakHistory(),
      },
    });

    expect(await screen.findByText("Daily Scores")).toBeTruthy();
    expect(screen.getByText("Any task")).toBeTruthy();
    expect(screen.getByRole("img", { name: /^Last 13 weeks/u })).toBeTruthy();
    expect(screen.getAllByRole("row").length).toBeGreaterThan(1);
  });

  it("shows nothing for a user who keeps no scores", async () => {
    renderRoute(page, {
      path: PATH,
      loaderData: {
        userScoreOverview: null,
        userScoreHistory: null,
        userStreakOverview: null,
        userStreakHistory: null,
      },
    });
    await untilSettled();
    expect(screen.queryByRole("row")).toBeNull();
    expect(screen.queryByText("Any task")).toBeNull();
    expect(screen.queryByText("Daily Scores")).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error:
      "There was an error displaying gamification information! Please try again!",
  });
});
