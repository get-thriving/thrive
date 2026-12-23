import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { StrataDrawer } from "#/core/infra/component/shell/strata-drawer";
import { renderWithProviders } from "#/core/testing/render";

describe("StrataDrawer", () => {
  it("has the rail's entries, with names, and closes when one is picked", async () => {
    const onClose = vi.fn();
    const { user } = renderWithProviders(
      <StrataDrawer open onClose={onClose} />,
      {
        routes: [{ path: "/app/workspace/apps/habits", Component: () => null }],
      },
    );

    // A modal drawer is a dialog to the reader, which the menu is in.
    const nav = await screen.findByRole("dialog", { name: "Main" });
    expect(within(nav).queryByRole("button", { name: /sidebar/u })).toBeNull();
    await user.click(within(nav).getByRole("link", { name: "Habits" }));
    expect(onClose).toHaveBeenCalled();
  });

  it("is not there while closed", async () => {
    renderWithProviders(
      <>
        <StrataDrawer open={false} onClose={() => {}} />
        <p>page</p>
      </>,
    );

    await screen.findByText("page");
    expect(screen.queryByRole("dialog")).toBeNull();
  });
});
