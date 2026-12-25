import type { Timestamp } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HabitSyncBanner } from "#/core/apps/habits/component/sync-banner";
import { aHabit } from "#/core/apps/habits/testing/habit";
import { renderWithProviders } from "#/core/testing/render";

describe("HabitSyncBanner", () => {
  it("says the task may be behind its habit, and leads to the habit", () => {
    renderWithProviders(
      <HabitSyncBanner
        habit={aHabit("7", "Run", {
          sync_pending_since: "2026-06-02T09:00:00Z" as Timestamp,
        })}
      />,
    );

    expect(screen.getByText(/Its habit, Run, was edited/)).toBeTruthy();
    expect(
      screen.getByRole("link", { name: "Go to habit" }).getAttribute("href"),
    ).toBe("/app/workspace/apps/habits/habits/7");
  });

  it("says nothing of a habit in sync, or of a task with none", () => {
    renderWithProviders(
      <>
        <HabitSyncBanner habit={aHabit("7", "Run")} />
        <HabitSyncBanner habit={null} />
        <HabitSyncBanner />
      </>,
    );

    expect(document.getElementById("habit-sync-banner")).toBeNull();
  });
});
