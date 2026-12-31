import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Logo } from "#/core/infra/component/logo";

describe("Logo", () => {
  it("is the app's logo", () => {
    render(<Logo />);

    expect(screen.getByAltText("Logo").getAttribute("src")).toBe("/logo.png");
  });
});
