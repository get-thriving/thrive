import { screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ChapterTag } from "#/core/apps/life_plan/sub/chapters/components/tag";
import { aChapter } from "#/core/apps/life_plan/testing/life-plan";
import { renderWithProviders } from "#/core/testing/render";

describe("ChapterTag", () => {
  it("names the chapter", async () => {
    renderWithProviders(
      <ChapterTag
        chapter={aChapter(
          "5",
          "University",
          "2",
          "absolute-year 2008",
          "absolute-year 2012",
        )}
      />,
    );

    expect(await screen.findByText("📖 University")).toBeTruthy();
  });
});
