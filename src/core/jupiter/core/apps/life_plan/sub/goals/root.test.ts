import type { Goal, GoalSummary } from "@jupiter/webapi-client";
import { describe, expect, it } from "vitest";

import {
  computeGoalHierarchicalNameFromRoot,
  sortGoalsNaturally,
} from "#/core/apps/life_plan/sub/goals/root";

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

describe("computeGoalHierarchicalNameFromRoot", () => {
  function goal(refId: string, name: string, parent: string | null) {
    return { ref_id: refId, name, parent_goal_ref_id: parent } as GoalSummary;
  }
  const RUN = goal("1", "Run far", null);
  const MARATHON = goal("2", "A marathon", "1");
  const SUB_FOUR = goal("3", "Under four hours", "2");
  const ALL = new Map([RUN, MARATHON, SUB_FOUR].map((g) => [g.ref_id, g]));

  it("names a goal after the goals above it", () => {
    expect(computeGoalHierarchicalNameFromRoot(SUB_FOUR, ALL)).toBe(
      "Run far / A marathon / Under four hours",
    );
    expect(computeGoalHierarchicalNameFromRoot(RUN, ALL)).toBe("Run far");
  });

  it("stops at a parent it does not know", () => {
    expect(
      computeGoalHierarchicalNameFromRoot(goal("4", "Lost", "9"), ALL),
    ).toBe("Lost");
  });

  it("stops at a parent it has seen, so a loop ends", () => {
    const a = goal("a", "A", "b");
    const b = goal("b", "B", "a");

    expect(
      computeGoalHierarchicalNameFromRoot(
        a,
        new Map([
          ["a", a],
          ["b", b],
        ]),
      ),
    ).toBe("A / B / A");
  });
});
