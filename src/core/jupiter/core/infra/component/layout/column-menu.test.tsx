import { screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ColumnMenu } from "#/core/infra/component/layout/column-menu";
import { StrataColumnKeyContext } from "#/core/infra/component/layout/strata-column-key-context";
import {
  strataClearMenuActions,
  strataSetMenuActions,
} from "#/core/infra/component/layout/strata-menu-actions";
import { aStrataCommand } from "#/core/infra/testing/strata-command";
import { renderWithProviders } from "#/core/testing/render";

describe("ColumnMenu", () => {
  afterEach(() => {
    strataClearMenuActions("habit", "first");
  });

  it("is nothing with no commands and no folded actions", async () => {
    renderWithProviders(
      <>
        <ColumnMenu headerId="leaf" entries={[]} />
        <p>page</p>
      </>,
    );

    await screen.findByText("page");
    expect(screen.queryByRole("button", { name: "Menu" })).toBeNull();
  });

  it("lists the folded actions, then the commands, and runs one after closing", async () => {
    const archive = vi.fn();
    const add = vi.fn();
    strataSetMenuActions("habit", {
      id: "first",
      commands: [aStrataCommand({ label: "Add note", run: add })],
    });
    const { user } = renderWithProviders(
      <StrataColumnKeyContext.Provider value="habit">
        <ColumnMenu
          headerId="leaf"
          entries={[
            { id: "leaf-history", label: "History", onSelect: () => {} },
            {
              id: "leaf-archive",
              label: "Archive",
              onSelect: archive,
              danger: true,
              hint: "⌫",
              divided: true,
            },
          ]}
        />
      </StrataColumnKeyContext.Provider>,
    );

    const button = await screen.findByRole("button", { name: "Menu" });
    expect(button.id).toBe("leaf-menu");
    expect(button).not.toHaveAttribute("aria-expanded");
    await user.click(button);
    expect(button).toHaveAttribute("aria-expanded", "true");

    const items = screen.getAllByRole("menuitem").map((it) => it.textContent);
    expect(items).toEqual(["Add note", "History", "Archive⌫"]);
    expect(screen.getAllByRole("separator")).toHaveLength(2);

    await user.click(screen.getByRole("menuitem", { name: /Archive/u }));
    expect(archive).toHaveBeenCalledOnce();
    expect(button).not.toHaveAttribute("aria-expanded");

    await user.click(button);
    await user.click(screen.getByRole("menuitem", { name: "Add note" }));
    expect(add).toHaveBeenCalledOnce();
  });
});
