import { InitiativeStatus } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { InitiativeList } from "#/core/apps/initiatives/component/list";
import {
  TODAY,
  aWeightEntry,
  anInitiative,
  anInitiativeFound,
} from "#/core/apps/initiatives/testing/initiative";
import { initiativeTimeline } from "#/core/apps/initiatives/timeline";
import { renderWithProviders } from "#/core/testing/render";

const ENTRIES = [
  anInitiativeFound(anInitiative("1", "Health", { is_key: true }), {
    measures: [aWeightEntry()],
  }),
  anInitiativeFound(
    anInitiative("2", "Plays", { status: InitiativeStatus.FINISHED }),
    { measures: null },
  ),
];

it("says when each is and how it is going, and leads to it", async () => {
  renderWithProviders(<InitiativeList entries={ENTRIES} today={TODAY} />);

  const health = await screen.findByRole("link", { name: /Health/u });
  expect(health).toHaveAttribute("href", "/app/workspace/apps/initiatives/1");
  expect(health).toHaveTextContent("🔑");
  expect(health).toHaveTextContent("Jan to Dec 2026");
  expect(health).toHaveTextContent("On track");
  expect(screen.getByRole("link", { name: /Plays/u })).toHaveTextContent(
    "Finished",
  );
  expect(document.querySelector("[aria-hidden] > div")).toBeNull();
});

it("has a bar for each on a timeline", async () => {
  const timeline = initiativeTimeline(
    ENTRIES.map((entry) => entry.initiative),
    TODAY,
    8,
  );
  renderWithProviders(
    <InitiativeList entries={ENTRIES} today={TODAY} timeline={timeline} />,
  );

  await screen.findByRole("link", { name: /Health/u });
  expect(document.querySelectorAll("a [aria-hidden] > div")).toHaveLength(4);
});
