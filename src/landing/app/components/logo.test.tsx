import { render } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Logo } from "~/components/logo";

describe("the logo", () => {
  it("is drawn at the size asked for, and hidden from screen readers", () => {
    const { container } = render(<Logo size={22} />);
    const image = container.querySelector("img")!;

    expect(image).toHaveAttribute("width", "22");
    expect(image).toHaveAttribute("height", "22");
    expect(image).toHaveAttribute("alt", "");
    expect(image).toHaveAttribute("aria-hidden", "true");
  });
});
