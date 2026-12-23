import { Menu } from "@mui/material";
import { screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import { ColumnMenuActions } from "#/core/infra/component/layout/column-menu-actions";
import type { StrataMenuActions } from "#/core/infra/component/layout/strata-menu-actions";
import { renderWithProviders } from "#/core/testing/render";
import { aStrataCommand } from "#/core/infra/testing/strata-command";

function show(group: StrataMenuActions, onClose: () => void) {
  return renderWithProviders(
    <Menu open anchorEl={document.body}>
      <ColumnMenuActions group={group} onClose={onClose} />
    </Menu>,
  );
}

describe("ColumnMenuActions", () => {
  it("runs an action, after closing the menu", async () => {
    const run = vi.fn();
    const onClose = vi.fn();
    const { user } = show(
      {
        id: "notes",
        title: "Notes",
        commands: [
          aStrataCommand({ label: "Add", run }),
          aStrataCommand({ label: "Clear", disabled: true }),
        ],
      },
      onClose,
    );

    expect(await screen.findByText("Notes")).toBeTruthy();
    expect(screen.getByRole("menuitem", { name: "Clear" })).toHaveAttribute(
      "aria-disabled",
      "true",
    );
    await user.click(screen.getByRole("menuitem", { name: "Add" }));
    expect(onClose).toHaveBeenCalledOnce();
    expect(run).toHaveBeenCalledOnce();
  });

  it("opens a filter's choices, marks the one on, and keeps a choice that stays open", async () => {
    const byAspect = vi.fn();
    const tag = vi.fn();
    const onClose = vi.fn();
    const { user } = show(
      {
        id: "list",
        commands: [
          aStrataCommand({
            label: "Group",
            detail: "By Aspect",
            choices: [
              aStrataCommand({ label: "None" }),
              aStrataCommand({
                label: "By Aspect",
                current: true,
                run: byAspect,
              }),
              aStrataCommand({ label: "Copii", stays: true, run: tag }),
            ],
          }),
        ],
      },
      onClose,
    );

    const group = await screen.findByRole("menuitem", { name: /Group/u });
    expect(group).toHaveTextContent("By Aspect ▸");
    expect(group).toHaveAttribute("aria-expanded", "false");
    await user.click(group);
    expect(group).toHaveTextContent("▾");

    await user.click(screen.getByRole("menuitem", { name: "Copii" }));
    expect(tag).toHaveBeenCalledOnce();
    expect(onClose).not.toHaveBeenCalled();

    const current = screen.getByRole("menuitem", { name: "By Aspect" });
    expect(current.querySelector("svg")).not.toBeNull();
    await user.click(current);
    expect(byAspect).toHaveBeenCalledOnce();
    expect(onClose).toHaveBeenCalledOnce();
  });
});
