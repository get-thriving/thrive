import { fireEvent, render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { SiteHeader } from "~/components/site-header";

const NAV = [
  ["Features", "/#features"],
  ["Get Thrive", "/#get"],
  ["Self-host", "/#self-host"],
  ["Pricing", "/#pricing"],
  ["Docs", "https://docs.example.com"],
  ["Discord", "https://community.example.com"],
  ["GitHub", "https://source.example.com"],
];

function linksOf(nav: HTMLElement) {
  return within(nav)
    .getAllByRole("link")
    .map((link) => [link.textContent, link.getAttribute("href")]);
}

describe("the header", () => {
  it("goes home from the brand", () => {
    render(<SiteHeader />);

    expect(screen.getByRole("link", { name: "Thrive home" })).toHaveAttribute(
      "href",
      "/",
    );
  });

  it("links the same places inline and in the phone menu", () => {
    render(<SiteHeader />);

    expect(linksOf(screen.getByRole("navigation", { name: "Main" }))).toEqual(
      NAV,
    );
    expect(
      linksOf(screen.getByRole("navigation", { name: "Main (menu)" })),
    ).toEqual([...NAV, ["Sign in", "https://app.example.com/app/workspace"]]);
  });

  it("closes the phone menu on following a link in it", () => {
    render(<SiteHeader />);
    const menu = document.querySelector("details")!;
    menu.setAttribute("open", "");

    fireEvent.click(
      within(screen.getByRole("navigation", { name: "Main (menu)" })).getByRole(
        "link",
        { name: "Pricing" },
      ),
    );

    expect(menu).not.toHaveAttribute("open");
  });

  it("signs in and gets started in the app", () => {
    render(<SiteHeader />);

    expect(screen.getAllByRole("link", { name: "Sign in" })[0]).toHaveAttribute(
      "href",
      "https://app.example.com/app/workspace",
    );
    expect(screen.getByRole("link", { name: "Get started" })).toHaveAttribute(
      "href",
      "https://app.example.com/app/workspace",
    );
  });
});
