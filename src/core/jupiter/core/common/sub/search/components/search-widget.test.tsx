import type { EntityId } from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { SearchWidget } from "#/core/common/sub/search/components/search-widget";
import {
  aSearchMatch,
  aSearchResult,
} from "#/core/common/sub/search/testing/search-match";
import { aGlobalError, noErrorSomeData } from "#/core/infra/action-result";
import { renderWithProviders } from "#/core/testing/render";

const screenSize = vi.hoisted(() => ({ big: true }));
vi.mock("#/core/infra/component/use-big-screen", () => ({
  useBigScreen: () => screenSize.big,
}));

// The search: Walk and Run for "w", nothing else; it fails for "boom".
function searchRoutes() {
  const asked: Array<Record<string, string>> = [];
  return {
    asked,
    routes: [
      {
        path: "/app/workspace/core/search-instant",
        loader: ({ request }: { request: Request }) => {
          const params = Object.fromEntries(
            new URL(request.url).searchParams.entries(),
          );
          asked.push(params);
          if (params.query === "boom") {
            return aGlobalError("Search is down");
          }
          const matches =
            params.query === "w"
              ? [
                  aSearchMatch(),
                  aSearchMatch({
                    ref_id: "5" as EntityId,
                    name: "Run" as never,
                  }),
                ]
              : [];
          return noErrorSomeData({ ...params, result: aSearchResult(matches) });
        },
      },
      {
        path: "/app/workspace/apps/habits/habits/:id",
        Component: () => <p>The habit</p>,
      },
    ],
  };
}

function query(): HTMLElement {
  return within(screen.getByRole("dialog")).getAllByRole("textbox", {
    name: "Query",
  })[0];
}

async function waitForTheDialogToClose() {
  await vi.waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
}

describe("SearchWidget", () => {
  it("opens to search, and shows what it finds", async () => {
    const server = searchRoutes();
    const { user } = renderWithProviders(
      <SearchWidget allTags={[]} allContacts={[]} />,
      { routes: server.routes },
    );

    await user.click(
      await screen.findByRole("button", { name: "Open search" }),
    );
    await vi.waitFor(() => expect(server.asked).toEqual([{}]));
    await user.type(query(), "w");

    expect(await screen.findByText("Showing 1–2 of 2 matches")).toBeTruthy();
    expect(server.asked[server.asked.length - 1]).toEqual({ query: "w" });
    // Going to a result closes the search.
    await user.click(screen.getByRole("link", { name: /Walk/u }));
    expect(await screen.findByText("The habit")).toBeTruthy();
    await waitForTheDialogToClose();
  });

  it("moves into the results by key, and back up to the query", async () => {
    const server = searchRoutes();
    const { user } = renderWithProviders(
      <SearchWidget allTags={[]} allContacts={[]} open />,
      { routes: server.routes },
    );

    await screen.findByRole("dialog");
    await user.type(query(), "w");
    await screen.findByText("Showing 1–2 of 2 matches");
    await user.keyboard("{ArrowDown}");
    expect(document.activeElement).toBe(
      screen.getByRole("link", { name: /Walk/u }),
    );
    await user.keyboard("{ArrowDown}");
    expect(document.activeElement).toBe(
      screen.getByRole("link", { name: /Run/u }),
    );
    await user.keyboard("{ArrowUp}{ArrowUp}");
    expect((document.activeElement as HTMLElement).dataset.searchQuery).toBe(
      "true",
    );
  });

  it("clears the query, filters, and says when the search fails", async () => {
    const server = searchRoutes();
    const { user } = renderWithProviders(
      <SearchWidget allTags={[]} allContacts={[]} open />,
      { routes: server.routes },
    );

    await screen.findByRole("dialog");
    await user.type(query(), "boom");
    expect(await screen.findByText("Search is down")).toBeTruthy();
    await user.click(
      screen.getAllByRole("button", { name: "Clear search query" })[0],
    );
    expect(query()).toHaveValue("");

    await user.click(
      screen.getAllByRole("button", { name: "Search filters" })[0],
    );
    await user.click(
      await screen.findByRole("switch", { name: "Include Archived" }),
    );
    await vi.waitFor(() =>
      expect(server.asked[server.asked.length - 1]).toEqual({
        includeArchived: "on",
      }),
    );
  });

  it("is opened and closed from outside, with no button of its own", async () => {
    const onOpenChange = vi.fn();
    const server = searchRoutes();
    const { user } = renderWithProviders(
      <SearchWidget
        allTags={[]}
        allContacts={[]}
        open
        onOpenChange={onOpenChange}
        hideTrigger
      />,
      { routes: server.routes },
    );

    await screen.findByRole("dialog");
    expect(screen.queryByRole("button", { name: "Open search" })).toBeNull();
    await user.click(
      screen.getAllByRole("button", { name: "Close search" })[0],
    );
    expect(onOpenChange).toHaveBeenCalledWith(false);
  });

  it("does not search until it is opened", async () => {
    const server = searchRoutes();
    renderWithProviders(<SearchWidget allTags={[]} allContacts={[]} />, {
      routes: server.routes,
    });

    await screen.findByRole("button", { name: "Open search" });
    await new Promise((resolve) => setTimeout(resolve, 400));
    expect(server.asked).toEqual([]);
  });

  it.each([
    [true, "lays out in one row on a big screen"],
    [false, "fills a small screen, with a close button of its own"],
  ])("%s: %s", async (big) => {
    screenSize.big = big;
    try {
      const server = searchRoutes();
      const { user } = renderWithProviders(
        <SearchWidget allTags={[]} allContacts={[]} />,
        { routes: server.routes },
      );

      await user.click(
        await screen.findByRole("button", { name: "Open search" }),
      );
      const smallClose = document.getElementById("instant-search-close-small")!;

      expect(getComputedStyle(smallClose.parentElement!).display).toBe(
        big ? "none" : "flex",
      );
    } finally {
      screenSize.big = true;
    }
  });
});
