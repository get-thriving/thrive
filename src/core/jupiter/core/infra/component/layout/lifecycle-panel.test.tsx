import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { LifecyclePanel } from "#/core/infra/component/layout/lifecycle-panel";
import { renderWithProviders } from "#/core/testing/render";

describe("LifecyclePanel", () => {
  it("holds a page of signing up or in", async () => {
    renderWithProviders(
      <LifecyclePanel>
        <p>Sign in</p>
      </LifecyclePanel>,
    );

    expect(await screen.findByText("Sign in")).toBeTruthy();
  });

  it.each([
    [false, "600px"],
    [true, "420px"],
  ])("is as wide as asked (narrow: %s)", async (narrow, width) => {
    renderWithProviders(
      <LifecyclePanel narrow={narrow}>
        <p>Sign in</p>
      </LifecyclePanel>,
    );

    const panel = (await screen.findByText("Sign in")).parentElement!
      .parentElement!;

    expect(getComputedStyle(panel).width).toBe(width);
  });
});
