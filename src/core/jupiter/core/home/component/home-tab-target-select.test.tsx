import { HomeTabTarget } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { HomeTabTargetSelect } from "#/core/home/component/home-tab-target-select";
import { renderWithProviders } from "#/core/testing/render";

function value(): string {
  return document.querySelector<HTMLInputElement>("input[name='target']")!
    .value;
}

describe("HomeTabTargetSelect", () => {
  it("picks the screen a tab is for", async () => {
    const { user } = renderWithProviders(
      <HomeTabTargetSelect
        name="target"
        defaultValue={HomeTabTarget.BIG_SCREEN}
        inputsEnabled
      />,
    );

    expect(value()).toBe(HomeTabTarget.BIG_SCREEN);
    await user.click(screen.getByRole("button", { name: "Small Screen" }));
    expect(value()).toBe(HomeTabTarget.SMALL_SCREEN);
    // Clicking the picked one again does not leave none picked.
    await user.click(screen.getByRole("button", { name: "Small Screen" }));
    expect(value()).toBe(HomeTabTarget.SMALL_SCREEN);
  });

  it("changes nothing when inputs are off", () => {
    renderWithProviders(
      <HomeTabTargetSelect
        name="target"
        defaultValue={HomeTabTarget.SMALL_SCREEN}
        inputsEnabled={false}
      />,
    );

    expect(screen.getByRole("button", { name: "Big Screen" })).toBeDisabled();
  });
});
