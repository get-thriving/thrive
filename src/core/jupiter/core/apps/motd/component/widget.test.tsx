import type { MOTD, WidgetGeometry } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { MOTDWidget } from "#/core/apps/motd/component/widget";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

describe("MOTDWidget", () => {
  it("quotes the day's message, and links to who said it", async () => {
    renderWithProviders(
      <MOTDWidget
        rightNow={DateTime.fromISO("2026-06-15T09:00:00Z")}
        timezone={"UTC" as never}
        topLevelInfo={makeTopLevelInfo()}
        geometry={{} as WidgetGeometry}
        motd={
          {
            quote: "Well begun is half done.",
            author: "Aristotle",
            wikiquote_link: "https://en.wikiquote.org/wiki/Aristotle",
          } as MOTD
        }
      />,
    );

    expect(await screen.findByText(/Well begun is half done\./u)).toBeTruthy();
    const link = screen.getByRole("link", { name: "Aristotle" });
    expect(link.getAttribute("href")).toBe(
      "https://en.wikiquote.org/wiki/Aristotle",
    );
    expect(link.getAttribute("target")).toBe("_blank");
    expect(link.getAttribute("rel")).toBe("noopener noreferrer");
  });
});
