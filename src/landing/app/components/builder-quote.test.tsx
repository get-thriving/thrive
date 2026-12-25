import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { BuilderQuote } from "~/components/builder-quote";

describe("the builder's quote", () => {
  it("is a section of its own, with the quote", () => {
    render(<BuilderQuote />);

    expect(
      screen.getByRole("region", { name: "From the builder" }),
    ).toHaveTextContent("I'm running my life via Thrive.");
  });

  it("links the community and the source", () => {
    render(<BuilderQuote />);

    expect(
      screen.getByRole("link", { name: "Join the Discord" }),
    ).toHaveAttribute("href", "https://community.example.com");
    expect(screen.getByRole("link", { name: "GitHub" })).toHaveAttribute(
      "href",
      "https://source.example.com",
    );
  });
});
