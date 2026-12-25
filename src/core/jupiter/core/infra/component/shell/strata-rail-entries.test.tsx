import { WorkspaceFeature } from "@jupiter/webapi-client";
import { screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { StrataRailEntries } from "#/core/infra/component/shell/strata-rail-entries";
import { renderWithProviders } from "#/core/testing/render";
import { aWorkspace } from "#/core/workspaces/testing/workspace";

describe("StrataRailEntries", () => {
  it("lists the places the workspace's features open, the one here marked", async () => {
    renderWithProviders(
      <StrataRailEntries
        expanded
        canExpand={false}
        onToggleExpanded={() => {}}
      />,
      {
        path: "/app/workspace/apps/habits/3",
        topLevelInfo: { workspace: aWorkspace([WorkspaceFeature.TODO_TASK]) },
      },
    );

    const habits = await screen.findByRole("link", { name: "Habits" });
    expect(habits.getAttribute("aria-current")).toBe("page");
    expect(
      screen.getByRole("link", { name: "Home" }).getAttribute("aria-current"),
    ).toBeNull();
    expect(screen.queryByRole("link", { name: "Todos" })).toBeNull();
    expect(screen.queryByRole("button", { name: /sidebar/u })).toBeNull();
  });

  it("opens the rest behind More, and closes the drawer on a pick", async () => {
    const onNavigate = vi.fn();
    const { user } = renderWithProviders(
      <StrataRailEntries
        expanded={false}
        canExpand
        onToggleExpanded={() => {}}
        onNavigate={onNavigate}
      />,
      {
        routes: [
          { path: "/app/workspace/tools/report", Component: () => null },
        ],
      },
    );

    const more = await screen.findByRole("button", { name: "More" });
    expect(more.getAttribute("aria-expanded")).toBe("false");
    await user.click(more);

    const menu = await screen.findByRole("menu");
    expect(within(menu).getByText("Tools")).toBeTruthy();
    await user.click(within(menu).getByRole("menuitem", { name: "Report" }));
    expect(onNavigate).toHaveBeenCalledOnce();
  });

  it("offers to widen the rail where there is room", async () => {
    const onToggleExpanded = vi.fn();
    const { user } = renderWithProviders(
      <StrataRailEntries
        expanded={false}
        canExpand
        onToggleExpanded={onToggleExpanded}
      />,
    );

    await user.click(
      await screen.findByRole("button", { name: "Expand sidebar" }),
    );
    expect(onToggleExpanded).toHaveBeenCalledOnce();
  });
});
