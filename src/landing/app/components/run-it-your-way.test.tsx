import { render, screen, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { RunItYourWay } from "~/components/run-it-your-way";

function panel(id: string) {
  return document.getElementById(id)!;
}

describe("the ways to run it", () => {
  it("gets Thrive for every platform", () => {
    render(<RunItYourWay />);
    const cloud = panel("get");

    expect(
      within(cloud)
        .getAllByRole("link")
        .map((link) => [link.textContent, link.getAttribute("href")]),
    ).toEqual([
      ["Web", "https://app.example.com/app/workspace"],
      [
        "macOS",
        "https://app.example.com/apps-latest-versions?distribution=mac-web",
      ],
      [
        "iOS",
        "https://app.example.com/apps-latest-versions?distribution=app-store",
      ],
      [
        "Android",
        "https://app.example.com/apps-latest-versions?distribution=google-play-store",
      ],
      ["CLI", "https://docs.example.com/concepts/clients/"],
      ["Get started", "https://app.example.com/app/workspace"],
    ]);
  });

  it("prices the cloud by the month and by the year", () => {
    render(<RunItYourWay />);

    expect(panel("get")).toHaveTextContent(
      "Free for 30 days, then US$5 a month or US$50 a year",
    );
  });

  it("prices a self-hosted license, and shows how to run it", () => {
    render(<RunItYourWay />);
    const selfHost = panel("self-host");

    expect(selfHost).toHaveTextContent(
      "US$50 a year. One instance, up to five people. Free for 30 days",
    );
    expect(selfHost).toHaveTextContent("Elastic License 2.0");
    expect(
      within(selfHost).getByRole("link", {
        name: "Read the self-hosting guide",
      }),
    ).toHaveAttribute("href", "https://docs.example.com/how-tos/self-hosting/");
    expect(
      within(selfHost).getByRole("link", { name: "View on GitHub" }),
    ).toHaveAttribute("href", "https://source.example.com");
  });

  it("is where the hero's self-host link goes", () => {
    render(<RunItYourWay />);

    expect(
      screen
        .getByRole("heading", { name: "Run it your way." })
        .closest("section"),
    ).toHaveAttribute("id", "run");
  });
});
