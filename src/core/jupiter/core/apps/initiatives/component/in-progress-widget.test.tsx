import type {
  InitiativeFindResultEntry,
  WidgetGeometry,
} from "@jupiter/webapi-client";
import { InitiativeProgressState } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { expect, it } from "vitest";

import { InitiativesInProgressWidget } from "#/core/apps/initiatives/component/in-progress-widget";
import {
  aGymEntry,
  aWeightEntry,
  anInitiative,
  anInitiativeFound,
} from "#/core/apps/initiatives/testing/initiative";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

function show(inProgress: InitiativeFindResultEntry[]) {
  return renderWithProviders(
    <InitiativesInProgressWidget
      rightNow={DateTime.fromISO("2026-06-15T09:00:00Z")}
      timezone={"UTC" as never}
      topLevelInfo={makeTopLevelInfo()}
      geometry={{} as WidgetGeometry}
      initiatives={{ inProgress, chosen: [] }}
    />,
  );
}

it("shows them with the key ones first, and how each is going", async () => {
  show([
    anInitiativeFound(anInitiative("1", "Read the plays"), {
      measures: [aGymEntry()],
    }),
    anInitiativeFound(
      anInitiative("2", "Health", { is_key: true, start_date: "2026-04" }),
      {
        measures: [
          aGymEntry({ progress: { state: InitiativeProgressState.BEHIND } }),
          aWeightEntry(),
        ],
      },
    ),
  ]);

  expect(await screen.findByText("🧭 Initiatives In Progress")).toBeTruthy();
  const [health, plays] = screen.getAllByRole("link");
  expect(health).toHaveAttribute("href", "/app/workspace/apps/initiatives/2");
  expect(health).toHaveTextContent("Apr to Dec 2026, 29 weeks left");
  expect(health).toHaveTextContent("1 behind");
  expect(screen.getByRole("img", { name: "Outcomes: on track" })).toBeTruthy();
  expect(screen.getByRole("img", { name: "Efforts: behind" })).toBeTruthy();
  expect(plays).toHaveTextContent("Read the plays");
  expect(plays).not.toHaveTextContent("Outcomes");
});

it("leads to a new one when none is in progress", async () => {
  show([]);

  expect(await screen.findByText("No Initiatives In Progress")).toBeTruthy();
  expect(screen.getByRole("link", { name: "Add New" })).toHaveAttribute(
    "href",
    "/app/workspace/apps/initiatives/new",
  );
});
