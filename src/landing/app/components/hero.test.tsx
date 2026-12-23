import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { Hero } from "~/components/hero";

describe("the hero", () => {
  it("says what the page is about", () => {
    render(<Hero />);

    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
      "Everything you're working toward, on one screen.",
    );
  });

  it("starts people in the app or in running it themselves", () => {
    render(<Hero />);

    expect(screen.getByRole("link", { name: "Get started" })).toHaveAttribute(
      "href",
      "https://app.example.com/app/workspace",
    );
    expect(screen.getByRole("link", { name: "Self-host it" })).toHaveAttribute(
      "href",
      "#run",
    );
  });

  it("gives the trial and the lowest price", () => {
    render(<Hero />);

    expect(
      screen.getByText(/Free for 30 days, then from US\$5 a month\./u),
    ).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "See pricing" })).toHaveAttribute(
      "href",
      "#pricing",
    );
  });
});
