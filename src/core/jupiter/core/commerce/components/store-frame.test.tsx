import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StoreFrame } from "#/core/commerce/components/store-frame";
import { renderWithProviders } from "#/core/testing/render";

describe("StoreFrame", () => {
  it("puts the store's pages in the frame of the signed out pages", () => {
    renderWithProviders(
      <StoreFrame>
        <p>Buy a license</p>
      </StoreFrame>,
    );

    expect(screen.getByText("Buy a license")).toBeTruthy();
    expect(screen.getByRole("banner")).toBeTruthy();
  });
});
