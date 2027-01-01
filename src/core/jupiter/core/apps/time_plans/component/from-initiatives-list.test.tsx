import { InitiativeStatus, WorkspaceFeature } from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import { expect, it, vi } from "vitest";

import {
  aCheckEntry,
  aGymEntry,
  anInitiative,
  anInitiativeFound,
} from "#/core/apps/initiatives/testing/initiative";
import { anAspect, aGoal } from "#/core/apps/life_plan/testing/life-plan";
import { FromInitiativesList } from "#/core/apps/time_plans/component/from-initiatives-list";
import type { PlannableInitiative } from "#/core/apps/time_plans/from-initiatives";
import { renderWithProviders } from "#/core/testing/render";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const LIFE = anAspect("1", "Life", null) as never;
const GROUPS: PlannableInitiative[] = [
  {
    entry: anInitiativeFound(anInitiative("1", "Health"), {
      aspect: LIFE,
      goal: aGoal("2", "Get in shape", "1") as never,
    }),
    offered: [aGymEntry(), aCheckEntry()],
    planned: ["Walk", "Plan the meals"],
    notDue: [],
  },
  {
    entry: anInitiativeFound(
      anInitiative("3", "Be strong", { status: InitiativeStatus.NOT_STARTED }),
      { aspect: LIFE },
    ),
    offered: [aGymEntry({ measure: { ref_id: "16" } })],
    planned: [],
    notDue: ["Yearly check"],
  },
];

function show(closed: WorkspaceFeature[] = [], picked: string[] = []) {
  const onPick = vi.fn();
  return {
    onPick,
    ...renderWithProviders(
      <FromInitiativesList
        groups={GROUPS}
        picked={new Set(picked)}
        onPick={onPick}
      />,
      { topLevelInfo: { workspace: aWorkspace(closed) } },
    ),
  };
}

it("says for each initiative what it is for, and what can't be added and why", async () => {
  show();

  const health = await screen.findByRole("region", { name: "Health" });
  expect(health).toHaveTextContent(
    "Get in shape, Jan to Dec 2026, In progress",
  );
  expect(health).toHaveTextContent("3x weekly, 90% by 31 Dec 2026");
  expect(health).toHaveTextContent(
    "In this plan already: Walk, Plan the meals.",
  );
  expect(health).not.toHaveTextContent("Nothing to do");
  const strong = screen.getByRole("region", { name: "Be strong" });
  expect(strong).toHaveTextContent("Life, Jan to Dec 2026, Not started");
  expect(strong).toHaveTextContent(
    "Nothing to do in this period: Yearly check.",
  );
  expect(strong).not.toHaveTextContent("already");
});

it("picks something by what it is, whichever initiative it is under", async () => {
  const { user, onPick } = show();

  const strong = await screen.findByRole("region", { name: "Be strong" });
  await user.click(within(strong).getByText("Go to the gym"));
  expect(onPick).toHaveBeenCalledWith("Habit:std:22");
});

it("does not say where in the life plan they are when there is none", async () => {
  show([WorkspaceFeature.LIFE_PLAN]);

  const health = await screen.findByRole("region", { name: "Health" });
  expect(health).toHaveTextContent("HealthJan to Dec 2026, In progress");
});
