import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { DocsPageLink } from "#/core/infra/component/docs-page-link";
import { renderWithProviders } from "#/core/testing/render";

describe("DocsPageLink", () => {
  it("opens the page of the docs on its own", async () => {
    renderWithProviders(
      <DocsPageLink page="concepts/habits">about habits</DocsPageLink>,
    );

    const link = await screen.findByRole("link", { name: "about habits" });

    expect(link).toHaveAttribute(
      "href",
      "https://docs.example/concepts/habits",
    );
    expect(link).toHaveAttribute("target", "_blank");
  });
});
