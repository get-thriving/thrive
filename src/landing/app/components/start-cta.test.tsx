import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { StartCta } from "~/components/start-cta";

describe("StartCta", () => {
  it("sends people to sign in to the app", () => {
    render(<StartCta />);

    expect(screen.getByRole("link", { name: "Get started" })).toHaveAttribute(
      "href",
      "https://app.example.com/app/workspace",
    );
  });

  it("points self-hosters to the section on running it", () => {
    render(<StartCta />);

    expect(screen.getByRole("link", { name: "Self-host it" })).toHaveAttribute(
      "href",
      "#run",
    );
  });
});
