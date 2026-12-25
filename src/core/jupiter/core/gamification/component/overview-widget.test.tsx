import type { WidgetGeometry } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { GamificationOverviewWidget } from "#/core/gamification/component/overview-widget";
import { aScoreOverview } from "#/core/gamification/testing/score";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

describe("GamificationOverviewWidget", () => {
  it("shows the user's scores under a title", () => {
    renderWithProviders(
      <GamificationOverviewWidget
        rightNow={DateTime.fromISO("2026-06-17T09:00:00Z")}
        timezone={"UTC" as never}
        topLevelInfo={makeTopLevelInfo()}
        geometry={{} as WidgetGeometry}
        gamificationOverview={aScoreOverview()}
      />,
    );

    expect(screen.getByText("Your Scores")).toBeTruthy();
    expect(screen.getByText("400")).toBeTruthy();
  });
});
