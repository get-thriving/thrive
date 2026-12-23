import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import {
  type EntityEventEntryData,
  EntityEventList,
} from "#/core/infra/component/layout/entity-event-list";
import { renderWithProviders } from "#/core/testing/render";

function anEntry(
  overrides: Partial<EntityEventEntryData> = {},
): EntityEventEntryData {
  return {
    mutation_id: "m1",
    entity_name: "Walk",
    mutation_name: "HabitUpdateUseCase",
    event_kind: "Updated",
    event_name: "Updated",
    timestamp: "2026-06-15T09:00:00Z",
    source: "WebUi@1.2.3",
    user_ref_id: "1",
    entity_version: 3,
    data: '{"name": "Walk"}',
    ...overrides,
  };
}

describe("EntityEventList", () => {
  it("says who did what to which entity, in which mutation", async () => {
    renderWithProviders(
      <EntityEventList
        entries={[
          anEntry(),
          anEntry({
            user_ref_id: "system",
            event_kind: "Archived",
            mutation_id: undefined,
            mutation_name: "GCUseCase",
          }),
          anEntry({
            user_ref_id: "guest",
            event_kind: "Shared",
            mutation_name: "Unknown",
          }),
          anEntry({ user_ref_id: "9" }),
        ]}
        usersById={{ "1": { ref_id: "1", name: "Ada" } }}
      />,
    );

    expect((await screen.findByText("Ada")).parentElement?.textContent).toBe(
      "Ada updated Walk in mutation HabitUpdate::Updated",
    );
    expect(
      screen
        .getAllByRole("link", { name: "HabitUpdate" })[0]
        .getAttribute("href"),
    ).toBe("/app/workspace/mutation-history/m1");
    expect(screen.getByText("System").parentElement?.textContent).toBe(
      "System archived Walk in mutation GC::Updated",
    );
    expect(screen.getByText("Guest").parentElement?.textContent).toBe(
      "Guest shared Walk::Updated",
    );
    expect(screen.getByText("Unknown")).toBeTruthy();
    expect(screen.getAllByText(/v3 · WebUi@1\.2\.3/u)).toHaveLength(4);
  });

  it("shows what changed on demand", async () => {
    const { user } = renderWithProviders(
      <EntityEventList entries={[anEntry()]} usersById={{}} />,
    );

    const toggle = await screen.findByRole("button", {
      name: "Show the data",
    });
    expect(toggle.getAttribute("aria-expanded")).toBe("false");
    await user.click(toggle);
    expect(
      screen.getByRole("button", { name: "Hide the data" }),
    ).toHaveAttribute("aria-expanded", "true");
    expect(screen.getByText('{"name": "Walk"}')).toBeVisible();
  });

  it("says when there is nothing", async () => {
    renderWithProviders(
      <>
        <EntityEventList entries={[]} usersById={{}} />
        <EntityEventList
          entries={[]}
          usersById={{}}
          emptyMessage="Nothing yet."
        />
      </>,
    );

    expect(await screen.findByText("No events found.")).toBeTruthy();
    expect(screen.getByText("Nothing yet.")).toBeTruthy();
  });
});
