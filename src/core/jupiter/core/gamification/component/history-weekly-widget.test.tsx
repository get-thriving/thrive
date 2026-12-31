import type { WidgetGeometry } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { GamificationHistoryWeeklyWidget } from "#/core/gamification/component/history-weekly-widget";
import { scoresAt } from "#/core/gamification/testing/score";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

describe("GamificationHistoryWeeklyWidget", () => {
  it("graphs just the weekly scores", () => {
    const weeks = scoresAt("2026-06-01", "2026-06-08", "2026-06-15");
    renderWithProviders(
      <GamificationHistoryWeeklyWidget
        rightNow={DateTime.fromISO("2026-06-17T09:00:00Z")}
        timezone={"UTC" as never}
        topLevelInfo={makeTopLevelInfo()}
        geometry={{} as WidgetGeometry}
        gamificationHistory={{
          daily_scores: weeks,
          weekly_scores: weeks,
          monthly_scores: weeks,
          quarterly_scores: weeks,
        }}
      />,
    );

    expect(
      screen.getAllByRole("heading").map((title) => title.textContent),
    ).toEqual(["Weekly Scores"]);
  });
});
