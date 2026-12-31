import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StandaloneContainer } from "#/core/infra/component/layout/standalone-container";
import { renderWithProviders } from "#/core/testing/render";

describe("StandaloneContainer", () => {
  it("stacks what it holds", async () => {
    renderWithProviders(
      <StandaloneContainer>
        <p>Sign in</p>
      </StandaloneContainer>,
    );

    expect(await screen.findByText("Sign in")).toBeTruthy();
  });
});
