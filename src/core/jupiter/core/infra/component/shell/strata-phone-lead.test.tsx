import { render, screen } from "@testing-library/react";
import { createMemoryRouter, Outlet, RouterProvider } from "react-router";
import { describe, expect, it, vi } from "vitest";

import {
  StrataColumnsContext,
  type StrataColumnsApi,
} from "#/core/infra/component/layout/strata-columns-context";
import { StrataPhoneLead } from "#/core/infra/component/shell/strata-phone-lead";
import { DisplayType } from "#/core/infra/component/use-nested-entities";
import { Providers } from "#/core/testing/render";

function show(columns: StrataColumnsApi | null, onOpenDrawer: () => void) {
  const router = createMemoryRouter(
    [
      {
        path: "/",
        Component: () => (
          <Providers>
            <StrataColumnsContext.Provider value={columns}>
              <StrataPhoneLead onOpenDrawer={onOpenDrawer} />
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
    { initialEntries: ["/habits/3"] },
  );
  render(<RouterProvider router={router} />);
}

describe("StrataPhoneLead", () => {
  it("says what page this is, under what, and goes back a panel", async () => {
    const focusOut = vi.fn(() => true);
    const onOpenDrawer = vi.fn();
    show(
      {
        position: { index: 1, count: 2 },
        focusOut,
      } as unknown as StrataColumnsApi,
      onOpenDrawer,
    );

    expect((await screen.findByText("Walk")).id).toBe("strata-phone-title");
    expect(screen.getByText("Habits /")).toBeTruthy();
    screen.getByRole("button", { name: "Back to the previous panel" }).click();
    expect(focusOut).toHaveBeenCalledOnce();
    expect(onOpenDrawer).not.toHaveBeenCalled();
  });

  it("opens the menu where there is nowhere to go back to", async () => {
    const onOpenDrawer = vi.fn();
    show(null, onOpenDrawer);

    (await screen.findByRole("button", { name: "Open the menu" })).click();
    expect(onOpenDrawer).toHaveBeenCalledOnce();
  });
});
