import type {
  ADate,
  EntityId,
  EntityName,
  HabitStreakInactivePeriod,
} from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StreakInactivePeriodStack } from "#/core/apps/habits/sub/streak_inactive_period/component/stack";
import { renderWithProviders } from "#/core/testing/render";

const SICK = {
  ref_id: "8" as EntityId,
  archived: false,
  name: "Down with a cold" as EntityName,
  habit_ref_id: "3",
  start_date: "2026-06-01" as ADate,
  end_date: "2026-06-05" as ADate,
} as HabitStreakInactivePeriod;

describe("StreakInactivePeriodStack", () => {
  it("links to each period, keeping the search", async () => {
    renderWithProviders(
      <StreakInactivePeriodStack
        habitRefId="3"
        periods={[SICK]}
        search="tab=streak"
      />,
    );

    expect(await screen.findByText("Down with a cold")).toBeTruthy();
    expect(screen.getByText("2026-06-01 to 2026-06-05")).toBeTruthy();
    expect(screen.getByRole("link").getAttribute("href")).toBe(
      "/app/workspace/apps/habits/habits/3/streak-inactive-periods/8?tab=streak",
    );
  });

  it("shows nothing when there are no periods", async () => {
    const { container } = renderWithProviders(
      <StreakInactivePeriodStack habitRefId="3" periods={[]} />,
    );

    await Promise.resolve();
    expect(container.querySelector("a")).toBeNull();
  });
});
