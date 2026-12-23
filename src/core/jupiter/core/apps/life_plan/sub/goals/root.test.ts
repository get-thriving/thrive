import type { Goal } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import { sortGoalsNaturally } from "#/core/apps/life_plan/sub/goals/root";

describe("sortGoalsNaturally", () => {
  it("sorts by name, numbers by value and letters regardless of case", () => {
    const goals = ["Goal 10", "goal 2", "Apple", "banana"].map(
      (name) => ({ name }) as Goal,
    );

    expect(sortGoalsNaturally(goals).map((goal) => goal.name)).toEqual([
      "Apple",
      "banana",
      "goal 2",
      "Goal 10",
    ]);
  });
});
