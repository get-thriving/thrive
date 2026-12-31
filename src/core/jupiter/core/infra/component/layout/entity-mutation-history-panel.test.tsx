import type { EntityId, NamedEntityTag } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { EntityMutationHistoryPanel } from "#/core/infra/component/layout/entity-mutation-history-panel";
import { renderWithProviders } from "#/core/testing/render";

describe("EntityMutationHistoryPanel", () => {
  it("loads the history of the entity and lists it", async () => {
    const asked: string[] = [];
    renderWithProviders(
      <EntityMutationHistoryPanel
        entityType={"Habit" as NamedEntityTag}
        entityRefId={"3" as EntityId}
      />,
      {
        routes: [
          {
            path: "/app/workspace/infra/entity-mutation-history",
            loader: ({ request }) => {
              asked.push(new URL(request.url).search);
              return {
                entries: [
                  {
                    mutation_id: "m1",
                    entity_name: null,
                    mutation_name: "HabitCreateUseCase",
                    event_kind: "Created",
                    event_name: "Created",
                    timestamp: "2026-06-15T09:00:00Z",
                    source: "WebUi",
                    user_ref_id: "1",
                    entity_version: 1,
                    data: null,
                  },
                ],
                users: [{ ref_id: "1", name: "Ada" }],
              };
            },
          },
        ],
      },
    );

    expect((await screen.findByText("Ada")).parentElement?.textContent).toBe(
      "Ada created Created in mutation HabitCreate::Created",
    );
    expect(asked).toEqual(["?entityType=Habit&entityRefId=3"]);
  });

  it("says when there is no history", async () => {
    renderWithProviders(
      <EntityMutationHistoryPanel
        entityType={"Habit" as NamedEntityTag}
        entityRefId={"3" as EntityId}
      />,
      {
        routes: [
          {
            path: "/app/workspace/infra/entity-mutation-history",
            loader: () => ({ entries: [], users: [] }),
          },
        ],
      },
    );

    expect(await screen.findByText("No history entries found.")).toBeTruthy();
  });
});
