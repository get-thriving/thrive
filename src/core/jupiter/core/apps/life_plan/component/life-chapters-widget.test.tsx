import type { WidgetGeometry } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { DateTime } from "luxon";
import { describe, expect, it } from "vitest";

import { LifeChaptersWidget } from "#/core/apps/life_plan/component/life-chapters-widget";
import { aChapter, anAspect } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";

const BASE = {
  rightNow: DateTime.fromISO("2026-06-15T09:00:00Z"),
  timezone: "UTC" as never,
  topLevelInfo: makeTopLevelInfo(),
  geometry: {} as WidgetGeometry,
};

describe("LifeChaptersWidget", () => {
  it("links to the active chapters, by the name of their aspect", async () => {
    renderWithProviders(
      <LifeChaptersWidget
        {...BASE}
        activeChapters={[
          aChapter("6", "Second job", "3", "absolute-year 2020", "present"),
          aChapter("7", "Marathons", "2", "absolute-year 2015", "present"),
          aChapter("8", "Unsorted", "9", "absolute-year 2015", "present"),
        ]}
        aspectsByRefId={{
          "2": anAspect("2", "Health", "1"),
          "3": anAspect("3", "Work", "1"),
        }}
      />,
    );

    const links = await screen.findAllByRole("link");
    expect(links.map((link) => link.textContent)).toEqual([
      "📖 Unsorted",
      "📖 Health / Marathons",
      "📖 Work / Second job",
    ]);
    expect(links[1].getAttribute("href")).toBe(
      "/app/workspace/apps/life-plan/chapters/7",
    );
  });

  it("says when there are no active chapters", async () => {
    renderWithProviders(<LifeChaptersWidget {...BASE} activeChapters={[]} />);

    expect(
      await screen.findByText("No active chapters right now."),
    ).toBeTruthy();
  });
});
