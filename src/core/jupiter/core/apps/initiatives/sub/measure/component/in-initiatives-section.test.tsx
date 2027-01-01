import type { InitiativeMeasureFindForSubjectResultEntry } from "@jupiter/webapi-client";
import { NamedEntityTag, WorkspaceFeature } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { InInitiativesSection } from "#/core/apps/initiatives/sub/measure/component/in-initiatives-section";
import {
  aGymEntry,
  anInitiative,
} from "#/core/apps/initiatives/testing/initiative";
import { renderWithProviders } from "#/core/testing/render";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

function show(
  entries: InitiativeMeasureFindForSubjectResultEntry[],
  options: { canAdd?: boolean; closed?: WorkspaceFeature[] } = {},
) {
  renderWithProviders(
    <>
      <p>A habit</p>
      <InInitiativesSection
        id="habit-initiatives"
        subject={{ tag: NamedEntityTag.HABIT, refId: "22" }}
        entries={entries}
        canAdd={options.canAdd ?? true}
      />
    </>,
    { topLevelInfo: { workspace: aWorkspace(options.closed) } },
  );
}

it("says what it is there for in each, and how it is going", async () => {
  show([
    { initiative: anInitiative("1", "Health"), measure: aGymEntry() },
    {
      initiative: anInitiative("2", "Be strong", { start_date: "2026-04" }),
      measure: aGymEntry({ measure: { ref_id: "16" } }),
    },
  ]);

  expect(await screen.findByText("2 initiatives")).toBeTruthy();
  const row = screen.getByRole("link", { name: /Health/u });
  expect(row).toHaveAttribute("href", "/app/workspace/apps/initiatives/1");
  expect(row).toHaveTextContent("Effort: 3x weekly, 90% by 31 Dec 2026");
  expect(row).toHaveTextContent("8 of 10, 80%");
  expect(row).toHaveTextContent("On track");
  expect(screen.getByRole("link", { name: /Be strong/u })).toBeTruthy();
  expect(screen.queryByText("Go to the gym")).toBeNull();
});

it("can add it to one", async () => {
  show([]);

  expect(await screen.findByText("none")).toBeTruthy();
  expect(
    screen.getByRole("link", { name: "Add To Initiative" }),
  ).toHaveAttribute(
    "href",
    "/app/workspace/apps/initiatives/add?subject=Habit%3Astd%3A22",
  );
});

it("can't add what is archived", async () => {
  show([], { canAdd: false });

  expect(
    await screen.findByRole("link", { name: "Add To Initiative" }),
  ).toHaveAttribute("aria-disabled", "true");
});

it("is not there without the app for them", async () => {
  show([], { closed: [WorkspaceFeature.INITIATIVES] });

  expect(await screen.findByText("A habit")).toBeTruthy();
  expect(screen.queryByText("Initiatives")).toBeNull();
});
