import { InitiativeStatus } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { InitiativeLifePlanList } from "#/core/apps/initiatives/component/life-plan-list";
import {
  aWeightEntry,
  anInitiative,
  anInitiativeFound,
} from "#/core/apps/initiatives/testing/initiative";
import { renderWithProviders } from "#/core/testing/render";

const HEALTH = anInitiativeFound(anInitiative("1", "Health"), {
  measures: [aWeightEntry()],
});
const SOFA = anInitiativeFound(
  anInitiative("2", "Get off the sofa", { status: InitiativeStatus.FINISHED }),
  { measures: null },
);

it("says in words when each is and how it is going", async () => {
  renderWithProviders(<InitiativeLifePlanList entries={[HEALTH]} />);

  const line = await screen.findByRole("link", { name: /Health/u });
  expect(line).toHaveAttribute("href", "/app/workspace/apps/initiatives/1");
  expect(line).toHaveTextContent("Jan to Dec 2026");
  expect(line).toHaveTextContent("On track");
  expect(screen.queryByRole("button")).toBeNull();
});

it("only counts the finished ones until they are asked for", async () => {
  const { user } = renderWithProviders(
    <InitiativeLifePlanList entries={[HEALTH, SOFA]} />,
  );

  const count = await screen.findByRole("button", {
    name: "1 finished initiative",
  });
  expect(screen.queryByText(/sofa/u)).toBeNull();
  await user.click(count);
  expect(await screen.findByRole("link", { name: /sofa/u })).toBeTruthy();
  await user.click(count);
  expect(screen.queryByText(/sofa/u)).toBeNull();
});
