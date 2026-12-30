import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { FloatingBox } from "#/core/infra/component/floating-box";
import { renderWithProviders } from "#/core/testing/render";

describe("the floating box", () => {
  it("stays at the bottom of the window, over the page and under a dialog", () => {
    renderWithProviders(<FloatingBox>Hello</FloatingBox>);

    expect(screen.getByText("Hello")).toHaveStyle({
      position: "fixed",
      bottom: "0px",
      zIndex: "1299",
    });
  });
});
