import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { useExpandedRailPreference } from "#/core/infra/component/use-expanded-rail-preference";
import { renderWithProviders } from "#/core/testing/render";

function Shows() {
  return <p>{useExpandedRailPreference() ? "labels" : "icons"}</p>;
}

describe("useExpandedRailPreference", () => {
  it("is what the user asked for", async () => {
    renderWithProviders(<Shows />, { rootData: { useExpandedRail: true } });

    expect(await screen.findByText("labels")).toBeTruthy();
  });

  it("is off without root data", async () => {
    renderWithProviders(<Shows />);

    expect(await screen.findByText("icons")).toBeTruthy();
  });
});
