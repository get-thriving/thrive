import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { WorkspaceContainer } from "#/core/infra/component/layout/workspace-container";
import { renderWithProviders } from "#/core/testing/render";

describe("WorkspaceContainer", () => {
  it("stacks what it holds", async () => {
    renderWithProviders(
      <WorkspaceContainer>
        <p>Habits</p>
      </WorkspaceContainer>,
    );

    expect(await screen.findByText("Habits")).toBeTruthy();
  });
});
