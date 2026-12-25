import type { EntityLink } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { TimePlanActivityTargetTypeChip } from "#/core/apps/time_plans/sub/activity/component/target-type-chip";
import { renderWithProviders } from "#/core/testing/render";

describe("TimePlanActivityTargetTypeChip", () => {
  it.each([
    ["TodoTask:std:3", "📝", "Todo", "MuiChip-colorInfo"],
    ["Habit:std:3", "🔄", "Habit", "MuiChip-colorWarning"],
    ["HabitStack:std:3", "📚", "Habit Stack", "MuiChip-colorWarning"],
    ["ChoreStack:std:3", "🧺", "Chore Stack", "MuiChip-colorWarning"],
    ["Chore:std:3", "🧹", "Chore", "MuiChip-colorWarning"],
    ["BigPlan:std:3", "🎯", "Big Plan", "MuiChip-colorSuccess"],
    ["InboxTask:std:3", "📥", "Task", "MuiChip-colorInfo"],
  ])("marks an activity for a %s", (target, icon, name, colour) => {
    renderWithProviders(
      <TimePlanActivityTargetTypeChip target={target as EntityLink} />,
    );

    const chip = screen.getByTitle(name);
    expect(chip.textContent).toBe(icon);
    expect(chip.classList.contains(colour)).toBe(true);
  });
});
