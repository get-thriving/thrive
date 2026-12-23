import { render, screen } from "@testing-library/react";
import { createMemoryRouter, Outlet, RouterProvider } from "react-router";
import { describe, expect, it, vi } from "vitest";

import {
  type StrataColumnsApi,
  StrataColumnsContext,
} from "#/core/infra/component/layout/strata-columns-context";
import { StrataBreadcrumb } from "#/core/infra/component/shell/strata-breadcrumb";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { Providers } from "#/core/testing/render";

function show(columns: StrataColumnsApi | null, at: string) {
  const router = createMemoryRouter(
    [
      {
        path: "/",
        Component: () => (
          <Providers>
            <StrataColumnsContext.Provider value={columns}>
              <StrataBreadcrumb />
            </StrataColumnsContext.Provider>
            <Outlet />
          </Providers>
        ),
        children: [
          {
            path: "habits",
            handle: { displayType: DisplayType.TRUNK, label: "Habits" },
            Component: Outlet,
            children: [
              {
                path: "3",
                handle: { displayType: DisplayType.LEAF, label: "Walk" },
                Component: () => null,
              },
            ],
          },
        ],
      },
    ],
    { initialEntries: [at] },
  );
  render(<RouterProvider router={router} />);
}

describe("StrataBreadcrumb", () => {
  it("is the path, each part going to its column, and the splits", async () => {
    const focusRoute = vi.fn();
    const focusColumn = vi.fn();
    show(
      {
        focusRoute,
        focusColumn,
        splits: [
          { id: "notes", title: "Notes", key: "split:notes", parentKey: "3" },
        ],
      } as unknown as StrataColumnsApi,
      "/habits/3",
    );

    const path = await screen.findByRole("navigation", { name: "Path" });
    expect(path.textContent).toBe("Habits/Walknotes");
    const walk = screen.getByRole("button", { name: "Walk" });
    expect(walk).toHaveAttribute("aria-current", "page");
    screen.getByRole("button", { name: "Habits" }).click();
    expect(focusRoute).toHaveBeenCalledWith(0);
    screen.getByRole("button", { name: "notes" }).click();
    expect(focusColumn).toHaveBeenCalledWith("split:notes");
  });

  it("is plain text without the columns, and nothing on the home page", async () => {
    show(null, "/habits");

    expect(await screen.findByText("Habits")).toHaveAttribute(
      "aria-current",
      "page",
    );
    expect(screen.queryByRole("button")).toBeNull();
  });

  it("is nothing where no route has a label", async () => {
    show(null, "/");

    await new Promise((resolve) => setTimeout(resolve, 10));
    expect(screen.queryByRole("navigation")).toBeNull();
  });
});
