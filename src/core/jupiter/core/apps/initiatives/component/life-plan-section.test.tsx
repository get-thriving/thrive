import { InitiativeStatus, WorkspaceFeature } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { expect, it } from "vitest";

import { InitiativeLifePlanSection } from "#/core/apps/initiatives/component/life-plan-section";
import {
  anInitiative,
  anInitiativeFound,
} from "#/core/apps/initiatives/testing/initiative";
import { renderWithProviders } from "#/core/testing/render";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

const show = (closed: WorkspaceFeature[] = []) =>
  renderWithProviders(
    <>
      <p>A goal</p>
      <InitiativeLifePlanSection
        id="goal-initiatives"
        place={{ aspectRefId: "1", goalRefId: "2" }}
        entries={[
          anInitiativeFound(
            anInitiative("1", "Sofa", { status: InitiativeStatus.FINISHED }),
          ),
          anInitiativeFound(anInitiative("2", "Health")),
        ]}
        inputsEnabled={true}
      />
    </>,
    { topLevelInfo: { workspace: aWorkspace(closed) } },
  );

it("lists them, what is going on first, and can have a new one there", async () => {
  show();

  expect(await screen.findByText("1 in progress, 1 finished")).toBeTruthy();
  const links = screen.getAllByRole("link", { name: /Health|Sofa/u });
  expect(links.map((it) => it.getAttribute("href"))).toEqual([
    "/app/workspace/apps/initiatives/2",
    "/app/workspace/apps/initiatives/1",
  ]);
  expect(screen.getByRole("link", { name: "New Initiative" })).toHaveAttribute(
    "href",
    "/app/workspace/apps/initiatives/new?aspect=1&goal=2",
  );
});

it("is not there without the app for them", async () => {
  show([WorkspaceFeature.INITIATIVES]);

  expect(await screen.findByText("A goal")).toBeTruthy();
  expect(screen.queryByText("Initiatives")).toBeNull();
});
