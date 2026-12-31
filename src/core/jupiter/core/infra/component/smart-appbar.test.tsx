import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SmartAppBar } from "#/core/infra/component/smart-appbar";
import { renderWithProviders } from "#/core/testing/render";

describe("SmartAppBar", () => {
  it("draws its controls in the app's bar, full or compact", async () => {
    renderWithProviders(
      <>
        <SmartAppBar>
          <button>Menu</button>
        </SmartAppBar>
        <SmartAppBar compact>
          <button>Back</button>
        </SmartAppBar>
      </>,
    );

    const bars = await screen.findAllByRole("banner");
    expect(bars).toHaveLength(2);
    expect(bars[1].textContent).toBe("Back");
  });
});
