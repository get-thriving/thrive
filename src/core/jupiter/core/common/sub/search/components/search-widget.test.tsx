import type { Contact, EntityId } from "@jupiter/webapi-client";
import { fireEvent, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { SearchWidget } from "#/core/common/sub/search/components/search-widget";
import {
  aSearchMatch,
  aSearchResult,
} from "#/core/common/sub/search/testing/search-match";
import { aGlobalError, noErrorSomeData } from "#/core/infra/action-result";
import { locationRoutes } from "#/core/common/sub/locations/testing/location-routes";
import { aTag } from "#/core/common/sub/tags/testing/tag";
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
          if (params.query === "many") {
            // A page of 30, of 45 matches in all.
            return noErrorSomeData({
              ...params,
              result: aSearchResult(
                Array.from({ length: 30 }, (_, i) =>
                  aSearchMatch({
                    ref_id: String(100 + i) as EntityId,
                    name: `Habit ${i}` as never,
                  }),
                ),
                45,
              ),
            });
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
      ...locationRoutes().routes,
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

  function lastAsked(server: ReturnType<typeof searchRoutes>) {
    return server.asked[server.asked.length - 1];
  }

  function shown(role: string, name: string): HTMLElement {
    // Both layouts are drawn, and only the big screen's is shown.
    return within(screen.getByRole("dialog")).getByRole(role, { name });
  }

  it("searches by the tags and contacts chosen", async () => {
    const server = searchRoutes();
    const { user } = renderWithProviders(
      <SearchWidget
        allTags={[aTag("t1", "health")]}
        allContacts={[{ ref_id: "c1", name: "Grace" } as Contact]}
        open
      />,
      { routes: server.routes },
    );

    await screen.findByRole("dialog");
    await user.click(shown("combobox", "Tags"));
    await user.click(await screen.findByRole("option", { name: "health" }));
    await user.click(shown("combobox", "Contacts"));
    await user.click(await screen.findByRole("option", { name: "Grace" }));

    await vi.waitFor(() =>
      expect(lastAsked(server)).toEqual({
        filterTagRefIds: "t1",
        filterContactRefIds: "c1",
      }),
    );
  });

  it("searches by the places chosen", async () => {
    const server = searchRoutes();
    const { user } = renderWithProviders(
      <SearchWidget allTags={[]} allContacts={[]} open />,
      { routes: server.routes },
    );

    await screen.findByRole("dialog");
    await user.type(shown("combobox", "Locations"), "gy");
    await user.click(await screen.findByRole("option", { name: "Gym" }));

    await vi.waitFor(() =>
      expect(lastAsked(server)).toEqual({ filterLocationRefIds: "2" }),
    );
  });

  it("searches by the filters of its panel", async () => {
    const server = searchRoutes();
    const { user } = renderWithProviders(
      <SearchWidget allTags={[]} allContacts={[]} open />,
      { routes: server.routes },
    );

    await screen.findByRole("dialog");
    await user.click(shown("button", "Search filters"));
    fireEvent.change(await screen.findByRole("spinbutton"), {
      target: { value: "5" },
    });
    await user.click(screen.getByRole("switch", { name: "Include Archived" }));
    await user.click(screen.getByRole("combobox", { name: "Filter Entities" }));
    await user.click(
      within(screen.getByRole("listbox")).getByRole("option", {
        name: "Habit",
      }),
    );
    await user.keyboard("{Escape}");
    const dates = {
      filterCreatedTimeAfter: "2026-01-01",
      filterCreatedTimeBefore: "2026-02-01",
      filterLastModifiedTimeAfter: "2026-03-01",
      filterLastModifiedTimeBefore: "2026-04-01",
      filterArchivedTimeAfter: "2026-05-01",
      filterArchivedTimeBefore: "2026-06-01",
    };
    for (const [name, value] of Object.entries(dates)) {
      fireEvent.change(
        document.querySelector<HTMLInputElement>(`input[name="${name}"]`)!,
        { target: { value } },
      );
    }

    await vi.waitFor(() =>
      expect(lastAsked(server)).toEqual({
        limit: "5",
        includeArchived: "on",
        filterEntityTags: "Habit",
        ...dates,
      }),
    );
  });

  it("goes back to the first page when what is searched for changes", async () => {
    const server = searchRoutes();
    const { user } = renderWithProviders(
      <SearchWidget allTags={[]} allContacts={[]} open />,
      { routes: server.routes },
    );

    await screen.findByRole("dialog");
    await user.type(query(), "many");
    await user.click(await screen.findByRole("button", { name: "2" }));
    await vi.waitFor(() =>
      expect(lastAsked(server)).toEqual({ query: "many", offset: "30" }),
    );

    await user.click(shown("button", "Search filters"));
    await user.click(
      await screen.findByRole("switch", { name: "Include Archived" }),
    );
    await vi.waitFor(() =>
      expect(lastAsked(server)).toEqual({
        query: "many",
        includeArchived: "on",
      }),
    );
  });

  it("opens the result with the focus, by its key", async () => {
    const server = searchRoutes();
    const { user } = renderWithProviders(
      <SearchWidget allTags={[]} allContacts={[]} open />,
      { routes: server.routes },
    );

    await screen.findByRole("dialog");
    await user.type(query(), "w");
    await screen.findByText("Showing 1–2 of 2 matches");
    await user.keyboard("{ArrowDown}{Enter}");

    expect(await screen.findByText("The habit")).toBeTruthy();
  });

  it("goes back to the query from any result, by the key of find", async () => {
    const server = searchRoutes();
    const { user } = renderWithProviders(
      <SearchWidget allTags={[]} allContacts={[]} open />,
      { routes: server.routes },
    );

    await screen.findByRole("dialog");
    await user.type(query(), "w");
    await screen.findByText("Showing 1–2 of 2 matches");
    await user.keyboard("{ArrowDown}{ArrowDown}");
    expect(document.activeElement).toBe(
      screen.getByRole("link", { name: /Run/u }),
    );
    await user.keyboard("f");

    expect((document.activeElement as HTMLElement).dataset.searchQuery).toBe(
      "true",
    );
  });

  it("leaves the keys of a filter to the filter", async () => {
    const server = searchRoutes();
    const { user } = renderWithProviders(
      <SearchWidget allTags={[aTag("t1", "health")]} allContacts={[]} open />,
      { routes: server.routes },
    );

    await screen.findByRole("dialog");
    await user.type(query(), "w");
    await screen.findByText("Showing 1–2 of 2 matches");
    const tags = shown("combobox", "Tags");
    await user.click(tags);
    await user.keyboard("{ArrowDown}");

    expect(document.activeElement).toBe(tags);
  });

  it("leaves the keys of a word being composed to the query", async () => {
    const server = searchRoutes();
    const { user } = renderWithProviders(
      <SearchWidget allTags={[]} allContacts={[]} open />,
      { routes: server.routes },
    );

    await screen.findByRole("dialog");
    await user.type(query(), "w");
    await screen.findByText("Showing 1–2 of 2 matches");
    fireEvent.keyDown(query(), { key: "Enter", isComposing: true });

    expect(document.activeElement).toBe(query());
  });

  it("opens its filters on a small screen too", async () => {
    screenSize.big = false;
    try {
      const server = searchRoutes();
      const { user } = renderWithProviders(
        <SearchWidget allTags={[]} allContacts={[]} open />,
        { routes: server.routes },
      );

      await screen.findByRole("dialog");
      await user.click(
        document.getElementById("instant-search-filters-small")!,
      );

      // The filters open with an animation; a switch's own box is never
      // drawn, so its label is what shows.
      await vi.waitFor(() =>
        expect(screen.getByText("Include Archived")).toBeVisible(),
      );
    } finally {
      screenSize.big = true;
    }
  });
});
