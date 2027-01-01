import type {
  InitiativeMeasureEntry,
  WidgetGeometry,
} from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import { DateTime } from "luxon";
import { expect, it } from "vitest";

import { InitiativeWidget } from "#/core/apps/initiatives/component/initiative-widget";
import {
  aGymEntry,
  aWeightEntry,
  anInitiative,
  anInitiativeFound,
} from "#/core/apps/initiatives/testing/initiative";
import { buildInitiativeWidgetProperties } from "#/core/home/sub/widget/root";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

function show(refId: string | null, measures: InitiativeMeasureEntry[] = []) {
  return renderWithProviders(
    <InitiativeWidget
      rightNow={DateTime.fromISO("2026-06-15T09:00:00Z")}
      timezone={"UTC" as never}
      topLevelInfo={makeTopLevelInfo()}
      geometry={{} as WidgetGeometry}
      settingsLocation="/app/workspace/home/settings/widgets/9"
      properties={buildInitiativeWidgetProperties(refId)}
      initiatives={{
        inProgress: [],
        chosen: [
          anInitiativeFound(anInitiative("1", "Read the plays")),
          anInitiativeFound(anInitiative("2", "Health"), { measures }),
        ],
      }}
    />,
  );
}

it("shows the chosen one, its outcomes and then its efforts", async () => {
  show("2", [aGymEntry(), aWeightEntry()]);

  const health = await screen.findByRole("link", { name: /Health/u });
  expect(health).toHaveAttribute("href", "/app/workspace/apps/initiatives/2");
  expect(health).toHaveTextContent("On track");
  expect(health).toHaveTextContent("Jan to Dec 2026, 29 weeks left");
  expect(screen.queryByText("Read the plays")).toBeNull();
  const [outcomes, efforts] = screen.getAllByRole("region");
  expect(outcomes).toHaveAccessibleName("Outcomes");
  expect(
    within(outcomes).getByRole("link", { name: /Weight/u }),
  ).toHaveAttribute("href", "/app/workspace/apps/initiatives/2/measures/11");
  expect(efforts).toHaveAccessibleName("Efforts");
  expect(within(efforts).getByText("Go to the gym")).toBeTruthy();
  expect(screen.queryByRole("list", { name: "Checkpoints" })).toBeNull();
});

it("says when the chosen one has nothing in it", async () => {
  show("2");

  expect(
    await screen.findByText("It has no outcomes or efforts yet."),
  ).toBeTruthy();
  expect(screen.queryByRole("region")).toBeNull();
});

it.each([
  ["none is chosen", null],
  ["the chosen one is gone", "7"],
])("leads to its settings when %s", async (_, refId) => {
  show(refId);

  expect(await screen.findByText("No Initiative To Show")).toBeTruthy();
  expect(
    screen.getByRole("link", { name: "Configure Widget" }),
  ).toHaveAttribute("href", "/app/workspace/home/settings/widgets/9");
});
