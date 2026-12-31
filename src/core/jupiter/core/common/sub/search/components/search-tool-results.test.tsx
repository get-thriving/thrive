import type { EntityId } from "@jupiter/webapi-client";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { SearchToolResults } from "#/core/common/sub/search/components/search-tool-results";
import {
  aSearchMatch,
  aSearchResult,
} from "#/core/common/sub/search/testing/search-match";
import { makeTopLevelInfo } from "#/core/testing/top-level-info";
import { renderWithProviders } from "#/core/testing/render";

const MATCHES = [
  aSearchMatch(),
  aSearchMatch({ ref_id: "5" as EntityId, name: "Run" as never }),
];

describe("SearchToolResults", () => {
  it("says what it found, and leads to it", async () => {
    const onNavigate = vi.fn();
    const { user } = renderWithProviders(
      <SearchToolResults
        topLevelInfo={makeTopLevelInfo()}
        result={aSearchResult(MATCHES)}
        pageSize={10}
        resultOffset={0}
        onResultOffsetChange={vi.fn()}
        onNavigateFromResult={onNavigate}
      />,
      {
        routes: [
          {
            path: "/app/workspace/apps/habits/habits/:id",
            Component: () => <p>habit</p>,
          },
        ],
      },
    );

    expect(await screen.findByText("Showing 1–2 of 2 matches")).toBeTruthy();
    // One page has no pages to pick.
    expect(screen.queryByRole("button", { name: "1" })).toBeNull();
    await user.click(screen.getByRole("link", { name: /Run/u }));
    expect(onNavigate).toHaveBeenCalled();
    expect(await screen.findByText("habit")).toBeTruthy();
  });

  it("says when it found nothing", async () => {
    renderWithProviders(
      <SearchToolResults
        topLevelInfo={makeTopLevelInfo()}
        result={aSearchResult([], 0)}
        pageSize={10}
        resultOffset={0}
        onResultOffsetChange={vi.fn()}
      />,
    );

    expect(await screen.findByText("No matches (0 total).")).toBeTruthy();
  });

  it("pages through many, showing the pages near the one shown", async () => {
    const onResultOffsetChange = vi.fn();
    const { user } = renderWithProviders(
      <SearchToolResults
        topLevelInfo={makeTopLevelInfo()}
        result={aSearchResult(MATCHES, 200)}
        pageSize={10}
        resultOffset={100}
        onResultOffsetChange={onResultOffsetChange}
      />,
    );

    expect(
      await screen.findByText("Showing 101–102 of 200 matches"),
    ).toBeTruthy();
    const pages = screen
      .getAllByRole("button")
      .map((button) => button.textContent);
    expect(pages).toEqual([
      "1",
      "…",
      "8",
      "9",
      "10",
      "11",
      "12",
      "13",
      "14",
      "…",
      "20",
    ]);
    expect(screen.getByRole("button", { name: "11" })).toHaveAttribute(
      "aria-pressed",
      "true",
    );
    await user.click(screen.getByRole("button", { name: "20" }));
    expect(onResultOffsetChange).toHaveBeenCalledWith(190);
  });
});
