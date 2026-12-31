import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { LegalPage } from "~/components/legal-page";

describe("a legal page", () => {
  it("has a title, an introduction, the day it took effect and its sections", () => {
    render(
      <LegalPage
        title="Terms"
        intro="Read these."
        effectiveDate="1 January 2026"
        sections={[
          {
            heading: "1. First",
            blocks: [
              "A paragraph.",
              ["One item", "Another item"],
              <a key="l" href="/x">
                A link
              </a>,
            ],
          },
          { blocks: ["Without a heading."] },
        ]}
      />,
    );

    expect(screen.getByRole("heading", { level: 1 })).toHaveTextContent(
      "Terms",
    );
    expect(screen.getByText("Read these.")).toBeInTheDocument();
    expect(screen.getByText("Effective 1 January 2026.")).toBeInTheDocument();
    expect(screen.getByRole("heading", { level: 2 })).toHaveTextContent(
      "1. First",
    );
    expect(
      screen.getAllByRole("listitem").map((item) => item.textContent),
    ).toEqual(["One item", "Another item"]);
    expect(screen.getByRole("link", { name: "A link" }).closest("p")).not.toBe(
      null,
    );
    expect(screen.getByText("Without a heading.")).toBeInTheDocument();
  });
});
