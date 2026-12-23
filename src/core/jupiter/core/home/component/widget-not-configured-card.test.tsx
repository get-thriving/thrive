import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { WidgetNotConfiguredCard } from "#/core/home/component/widget-not-configured-card";
import { renderWithProviders } from "#/core/testing/render";

describe("WidgetNotConfiguredCard", () => {
  it("says what is missing, and links to where it is chosen", () => {
    renderWithProviders(
      <WidgetNotConfiguredCard
        title="Key Habits"
        message="Pick the habits to show."
        settingsLocation="/app/workspace/home/settings/tabs/1/widgets/2"
      />,
    );

    expect(screen.getByText("Key Habits")).toBeTruthy();
    expect(screen.getByText("Pick the habits to show.")).toBeTruthy();
    expect(
      screen
        .getByRole("link", { name: "Configure Widget" })
        .getAttribute("href"),
    ).toBe("/app/workspace/home/settings/tabs/1/widgets/2");
  });

  it("has no link where it can't be configured from", () => {
    renderWithProviders(
      <WidgetNotConfiguredCard title="Key Habits" message="Nothing yet." />,
    );

    expect(screen.queryByRole("link")).toBeNull();
  });
});
