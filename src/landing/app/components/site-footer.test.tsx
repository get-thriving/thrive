import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SiteFooter } from "~/components/site-footer";

function linksIn(name: string) {
  return within(screen.getByRole("navigation", { name }))
    .getAllByRole("link")
    .map((link) => [link.textContent, link.getAttribute("href")]);
}

describe("the footer", () => {
  it("links the product, the community and the legal pages", () => {
    render(<SiteFooter />);

    expect(linksIn("Product")).toEqual([
      ["Features", "/#features"],
      ["Get Thrive", "/#get"],
      ["Self-host", "/#self-host"],
      ["Pricing", "/#pricing"],
      ["Docs", "https://docs.example.com"],
    ]);
    expect(linksIn("Community")).toEqual([
      ["Discord", "https://community.example.com"],
      ["GitHub", "https://source.example.com"],
    ]);
    expect(linksIn("Legal")).toEqual([
      ["Terms and conditions", "/terms-conditions"],
      ["Privacy policy", "/privacy-policy"],
    ]);
  });

  it("mails support", () => {
    render(<SiteFooter />);

    expect(
      screen.getByRole("link", { name: "support@example.com" }),
    ).toHaveAttribute("href", "mailto:support@example.com");
  });

  it("names the company that provides Thrive", () => {
    render(<SiteFooter />);

    expect(screen.getByText(/© 2026 Example Ltd/u)).toBeInTheDocument();
  });
});
