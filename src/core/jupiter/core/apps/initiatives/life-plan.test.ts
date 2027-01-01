import { InitiativeStatus } from "@jupiter/webapi-client";
import { expect, it } from "vitest";

import { placeInLifePlan } from "#/core/apps/initiatives/life-plan";
import {
  anInitiative,
  anInitiativeFound,
} from "#/core/apps/initiatives/testing/initiative";

it("puts each under its goal, or its aspect when that does not show", () => {
  const { byGoal, byAspect } = placeInLifePlan(
    [
      anInitiative("1", "Done", {
        goal_ref_id: "g",
        status: InitiativeStatus.FINISHED,
      }),
      anInitiative("2", "Shape", { goal_ref_id: "g" }),
      anInitiative("3", "No goal"),
      anInitiative("4", "An archived goal", { goal_ref_id: "gone" }),
    ].map((initiative) => anInitiativeFound(initiative)),
    new Set(["g"]),
  );

  const names = (groups: typeof byGoal) =>
    [...groups].map(([key, entries]) => [
      key,
      entries.map((it) => it.initiative.name),
    ]);
  expect(names(byGoal)).toEqual([["g", ["Shape", "Done"]]]);
  expect(names(byAspect)).toEqual([["1", ["An archived goal", "No goal"]]]);
});
