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
    } as never);

    expect(
      await page.loader(loaderArgs("/app/workspace/gamification")),
    ).toEqual({
      userScoreOverview: { daily_score: 3 },
      userScoreHistory: { weekly_scores: [] },
    });
  });
});

describe("the scores page, shown", () => {
  const PATH = "/app/workspace/gamification";

  it("shows the scores and how they went", async () => {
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
      },
    });

    expect(await screen.findByText("Daily Scores")).toBeTruthy();
    expect(screen.getAllByRole("row").length).toBeGreaterThan(1);
  });

  it("shows nothing for a user who keeps no scores", async () => {
    renderRoute(page, {
      path: PATH,
      loaderData: { userScoreOverview: null, userScoreHistory: null },
    });
    await untilSettled();
    expect(screen.queryByRole("row")).toBeNull();
    expect(screen.queryByText("Daily Scores")).toBeNull();
  });

  itExplainsLoadErrors(page, {
    path: PATH,
    error:
      "There was an error displaying gamification information! Please try again!",
  });
});
