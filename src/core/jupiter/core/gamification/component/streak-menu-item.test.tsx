import { MenuList } from "@mui/material";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { StreakMenuItem } from "#/core/gamification/component/streak-menu-item";
import { aStreak, aStreakOverview } from "#/core/gamification/testing/streak";
import { renderWithProviders } from "#/core/testing/render";

describe("StreakMenuItem", () => {
  it("shows both streaks, leads to their page and closes the menu", async () => {
    const onClick = vi.fn();
    const { user } = renderWithProviders(
      <MenuList>
        <StreakMenuItem
          overview={aStreakOverview({ any_habit: aStreak(1) })}
          onClick={onClick}
        />
      </MenuList>,
      {
        routes: [
          { path: "/app/workspace/gamification", Component: () => null },
        ],
      },
    );

    const item = screen.getByRole("menuitem");
    expect(item.textContent?.trim()).toBe("Any task 25 days Any habit 1 day");
    expect(item.getAttribute("href")).toBe("/app/workspace/gamification");

    await user.click(item);
    expect(onClick).toHaveBeenCalledTimes(1);
  });

  it("shows one where there are no habits", () => {
    renderWithProviders(
      <MenuList>
        <StreakMenuItem
          overview={aStreakOverview({ any_habit: null })}
          onClick={vi.fn()}
        />
      </MenuList>,
    );

    expect(screen.getByRole("menuitem").textContent?.trim()).toBe(
      "Any task 25 days",
    );
  });
});
