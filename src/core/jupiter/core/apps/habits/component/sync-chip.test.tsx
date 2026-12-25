import type { Timestamp } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HabitSyncChip } from "#/core/apps/habits/component/sync-chip";
import { aHabit } from "#/core/apps/habits/testing/habit";
import { renderWithProviders } from "#/core/testing/render";

describe("HabitSyncChip", () => {
  it("says a habit edited since its tasks were made is not synced", () => {
    renderWithProviders(
      <HabitSyncChip
        habit={aHabit("7", "Run", {
          sync_pending_since: "2026-06-02T09:00:00Z" as Timestamp,
        })}
      />,
    );

    expect(screen.getByText("Not synced")).toBeTruthy();
  });

  it("says nothing of a habit in sync", () => {
    renderWithProviders(<HabitSyncChip habit={aHabit("7", "Run")} />);

    expect(screen.queryByText("Not synced")).toBeNull();
  });
});
